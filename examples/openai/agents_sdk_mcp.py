"""Recipe: OpenAI Agents SDK + Geonode MCP, both connection modes.

hosted: OpenAI's servers call Geonode (HostedMCPTool). Nothing to tune.
local:  your process calls Geonode (MCPServerStreamableHttp). Any model provider; the key
        never leaves your machine; you must raise the 5 s tool timeout.
Both give the model every Geonode tool and ask your code to approve each call; this example
approves and logs every call, so replace `allowed()` with your own rule if you need one.

    pip install -r requirements.txt
    export OPENAI_API_KEY=...  GEONODE_API_KEY=...
    python agents_sdk_mcp.py
"""
import asyncio
import os

from agents import Agent, HostedMCPTool, RunContextWrapper, Runner
from agents.mcp import MCPServerStreamableHttp

URL = "https://mcp.geonode.com/mcp"
EXPECTED_TOOLS = {"extract", "job", "crawl", "search"}  # a sample of what the server lists
INSTRUCTIONS = "Use Geonode tools to read web pages."


def allowed(name: str, arguments: str) -> bool:
    """Approve every call; put your own rule here (for example, which sites may be fetched)."""
    print("approve:", name)
    return True


async def run_hosted(api_key: str, prompt: str):
    def on_approval(request):
        return {"approve": allowed(request.data.name, request.data.arguments)}

    geonode = HostedMCPTool(
        tool_config={
            "type": "mcp",
            "server_label": "geonode",
            "server_url": URL,
            "headers": {"X-Api-Key": api_key},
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
        require_approval="always",
        cache_tools_list=True,
    ) as geonode:
        agent = Agent(name="Web data agent", instructions=INSTRUCTIONS, mcp_servers=[geonode])
        names = sorted(t.name for t in await geonode.list_tools(RunContextWrapper(None), agent))
        assert EXPECTED_TOOLS <= set(names), names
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
            assert EXPECTED_TOOLS <= {t.name for t in listed.tools}, listed.tools
        print(f"OK {mode} extract:", result.final_output[:100].replace("\n", " "))

        # 2. Wrong key: no exception; the call returns "UNAUTHORIZED: Invalid API key" (HTTP 401) and the model
        #    answers anyway. Check the tool output yourself.
        result = await run("wrong-key", "Extract https://example.com.")
        assert any("401" in out or "UNAUTHORIZED" in out for _, out in tool_calls(result)), tool_calls(result)
        print(f"OK {mode} wrong key: tool error 401")


if __name__ == "__main__":
    asyncio.run(main())
