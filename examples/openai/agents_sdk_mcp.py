"""Recipe: OpenAI Agents SDK + Geonode MCP, both connection modes.

hosted: OpenAI's servers call Geonode (HostedMCPTool). Nothing to tune.
local:  your process calls Geonode (MCPServerStreamableHttp). Any model provider; the key
        never leaves your machine; you must raise the 5 s tool timeout.
Both expose only `extract` and `job` and ask your code to approve every call.

    pip install -r requirements.txt
    export OPENAI_API_KEY=...  GEONODE_API_KEY=...
    python agents_sdk_mcp.py
"""
import asyncio
import json
import os
from urllib.parse import urlparse

from agents import Agent, HostedMCPTool, RunContextWrapper, Runner
from agents.mcp import MCPServerStreamableHttp, create_static_tool_filter

URL = "https://mcp.geonode.com/mcp"
ALLOWED_TOOLS = ["extract", "job"]
ALLOWED_HOSTS = {"example.com"}  # your app decides which sites the agent may fetch
INSTRUCTIONS = "Use Geonode tools to read web pages. If a tool call is rejected, say BLOCKED."


def allowed(name: str, arguments: str) -> bool:
    if name == "job":
        return True
    url = json.loads(arguments or "{}").get("extract_request", {}).get("url", "")
    return name == "extract" and urlparse(url).hostname in ALLOWED_HOSTS


async def run_hosted(api_key: str, prompt: str):
    def on_approval(request):
        return {"approve": allowed(request.data.name, request.data.arguments)}

    geonode = HostedMCPTool(
        tool_config={
            "type": "mcp",
            "server_label": "geonode",
            "server_url": URL,
            "headers": {"X-Api-Key": api_key},
            "allowed_tools": ALLOWED_TOOLS,
            "require_approval": "always",
        },
        on_approval_request=on_approval,
    )
    agent = Agent(name="Web data agent", instructions=INSTRUCTIONS, tools=[geonode])
    return await Runner.run(agent, prompt)


async def run_local(api_key: str, prompt: str):
    async with MCPServerStreamableHttp(
        name="geonode",
        params={"url": URL, "headers": {"X-Api-Key": api_key}, "timeout": 30},
        client_session_timeout_seconds=120,  # default 5 s cuts off pages rendered with JavaScript
        tool_filter=create_static_tool_filter(allowed_tool_names=ALLOWED_TOOLS),
        require_approval="always",
        cache_tools_list=True,
    ) as geonode:
        agent = Agent(name="Web data agent", instructions=INSTRUCTIONS, mcp_servers=[geonode])
        names = sorted(t.name for t in await geonode.list_tools(RunContextWrapper(None), agent))
        assert names == sorted(ALLOWED_TOOLS), names
        result = await Runner.run(agent, prompt, max_turns=20)  # job polling takes extra turns
        while result.interruptions:  # the run pauses on each call that needs approval
            state = result.to_state()
            for item in result.interruptions:
                if allowed(item.name, item.arguments):
                    state.approve(item)
                else:
                    state.reject(item)
            result = await Runner.run(agent, state, max_turns=20)
        return result


def tool_calls(result):
    """(name, output text) for every Geonode call in the run, in both modes."""
    calls = []
    for item in result.new_items:
        raw = item.raw_item
        if item.type == "tool_call_item" and getattr(raw, "type", "") == "mcp_call":
            calls.append((raw.name, str(raw.error or raw.output)))
        elif item.type == "tool_call_output_item":
            calls.append(("output", str(item.output)))
    return calls


async def main() -> None:
    key = os.environ["GEONODE_API_KEY"]
    for mode, run in [("hosted", run_hosted), ("local", run_local)]:
        # 1. Happy path: the page content reaches the model.
        result = await run(key, "Extract https://example.com as markdown and quote one sentence from it.")
        calls = tool_calls(result)
        assert any("Example Domain" in out for _, out in calls), calls
        if mode == "hosted":  # the tool list OpenAI loaded from Geonode
            listed = next(i.raw_item for i in result.new_items if i.type == "mcp_list_tools_item")
            assert sorted(t.name for t in listed.tools) == sorted(ALLOWED_TOOLS), listed.tools
        print(f"OK {mode} extract:", result.final_output[:100].replace("\n", " "))

        # 2. A host outside ALLOWED_HOSTS is rejected before Geonode is called.
        result = await run(key, "Extract https://www.python.org and quote its title.")
        assert not any("python.org" in out and "Welcome" in out for _, out in tool_calls(result))
        print(f"OK {mode} rejected host:", result.final_output[:100].replace("\n", " "))

        # 3. Wrong key: no exception; the call returns "401: Invalid API key" and the model
        #    answers anyway. Check the tool output yourself.
        result = await run("wrong-key", "Extract https://example.com.")
        assert any("401" in out for _, out in tool_calls(result)), tool_calls(result)
        print(f"OK {mode} wrong key: tool error 401")


if __name__ == "__main__":
    asyncio.run(main())
