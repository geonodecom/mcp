"""Recipe: OpenAI Responses API + Geonode remote MCP.

OpenAI's servers call https://mcp.geonode.com/mcp with your Geonode API key in X-Api-Key.
Only `extract` and `job` are exposed, and every tool call waits for your code to approve it.

    pip install -r requirements.txt
    export OPENAI_API_KEY=...  GEONODE_API_KEY=...
    python responses_mcp.py
"""
import json
import os
from urllib.parse import urlparse

from openai import OpenAI

MODEL = "gpt-5.1"
ALLOWED_TOOLS = ["extract", "job"]
ALLOWED_HOSTS = {"example.com"}  # your app decides which sites the agent may fetch


def geonode_tool(api_key: str) -> dict:
    return {
        "type": "mcp",
        "server_label": "geonode",
        "server_url": "https://mcp.geonode.com/mcp",
        "headers": {"X-Api-Key": api_key},
        "allowed_tools": ALLOWED_TOOLS,
        "require_approval": "always",
    }


def approve(call) -> bool:
    """Approve an extract only for allowed hosts; approve job polling as is."""
    if call.name == "job":
        return True
    url = json.loads(call.arguments).get("extract_request", {}).get("url", "")
    return call.name == "extract" and urlparse(url).hostname in ALLOWED_HOSTS


def ask(client: OpenAI, api_key: str, prompt: str):
    tool = geonode_tool(api_key)
    response = client.responses.create(model=MODEL, tools=[tool], input=prompt)
    items = list(response.output)  # every output item of every round, for the checks below
    for _ in range(10):  # each round answers the approval requests of the previous response
        requests = [item for item in response.output if item.type == "mcp_approval_request"]
        if not requests:
            return response, items
        decisions = [
            {"type": "mcp_approval_response", "approval_request_id": r.id, "approve": approve(r)}
            for r in requests
        ]
        print("approvals:", [(r.name, d["approve"]) for r, d in zip(requests, decisions)])
        response = client.responses.create(
            model=MODEL, tools=[tool], previous_response_id=response.id, input=decisions
        )
        items += response.output
    raise RuntimeError("too many approval rounds")


def main() -> None:
    client = OpenAI()
    key = os.environ["GEONODE_API_KEY"]

    # 1. Happy path: the page content reaches the model.
    response, items = ask(client, key, "Extract https://example.com as markdown and quote its main heading.")
    listed = next(i for i in items if i.type == "mcp_list_tools")
    names = sorted(t.name for t in listed.tools)
    assert names == sorted(ALLOWED_TOOLS), names
    calls = [i for i in items if i.type == "mcp_call"]
    assert any(c.name == "extract" and not c.error for c in calls), calls
    assert "Example Domain" in response.output_text, response.output_text
    print("OK extract:", response.output_text[:120])

    # 2. Approval rejects a host outside ALLOWED_HOSTS: no extract runs.
    response, items = ask(client, key, "Extract https://www.python.org and quote its title. If you cannot, say BLOCKED.")
    assert not any(i.type == "mcp_call" and i.name == "extract" and not i.error for i in items)
    print("OK rejected host:", response.output_text[:120])

    # 3. Wrong Geonode key: no exception. The tool list still loads, the call comes back
    #    as a tool error "401: Invalid API key", and the model answers anyway.
    #    Check mcp_call.error yourself; do not trust the text answer alone.
    response, items = ask(client, "wrong-key", "Extract https://example.com.")
    errors = [str(i.error) for i in items if i.type == "mcp_call" and i.error]
    assert any("401" in e for e in errors), errors
    print("OK wrong key: tool error 401")


if __name__ == "__main__":
    main()
