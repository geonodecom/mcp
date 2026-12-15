"""Recipe: Claude Agent SDK + Geonode MCP.

The SDK runs Claude Code as a child process; that process calls Geonode, so the Geonode key
never leaves your machine. The agent gets every Geonode tool.

    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...  GEONODE_API_KEY=...
    python agent_sdk_mcp.py
"""
import os

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    SystemMessage,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

URL = "https://mcp.geonode.com/mcp"
EXPECTED_TOOLS = {"extract", "job", "crawl", "search"}  # a sample of what the server lists
INSTRUCTIONS = "Use Geonode tools to read web pages."


async def run(api_key: str, prompt: str) -> dict:
    options = ClaudeAgentOptions(
        mcp_servers={"geonode": {"type": "http", "url": URL, "headers": {"X-Api-Key": api_key}}},
        tools=[],  # no built-in tools (Bash, WebFetch, ...): Geonode is the only way to the web
        allowed_tools=["mcp__geonode__*"],  # run Geonode tools without asking; names are mcp__<server>__<tool>
        system_prompt=INSTRUCTIONS,
        setting_sources=[],  # ignore ~/.claude settings, plugins and MCP servers on this machine
        strict_mcp_config=True,
        max_turns=10,  # each job status check is one turn
    )
    out = {"tools": None, "calls": [], "results": [], "text": ""}
    async with ClaudeSDKClient(options) as client:
        await client.query(prompt)
        async for msg in client.receive_response():
            if isinstance(msg, SystemMessage) and msg.subtype == "init":
                out["tools"] = sorted(msg.data["tools"])
            elif isinstance(msg, AssistantMessage):
                out["calls"] += [b.name for b in msg.content if isinstance(b, ToolUseBlock)]
            elif isinstance(msg, UserMessage) and isinstance(msg.content, list):
                out["results"] += [
                    (bool(b.is_error), str(b.content)) for b in msg.content if isinstance(b, ToolResultBlock)
                ]
            elif isinstance(msg, ResultMessage):
                out["text"] = (msg.result or "").replace("\n", " ")[:100]
    return out


async def main() -> None:
    key = os.environ["GEONODE_API_KEY"]

    # 1. Every Geonode tool reaches the model, and the page content comes back.
    r = await run(key, "Extract https://example.com as markdown and quote one sentence from it.")
    names = {t.removeprefix("mcp__geonode__") for t in r["tools"]}
    assert EXPECTED_TOOLS <= names, r["tools"]
    print(f"OK tools: {len(names)}")
    assert any(not err and "Example Domain" in out for err, out in r["results"]), r["results"]
    print("OK extract:", r["text"])

    # 2. Wrong key: the session connects (the tool list is public); the call fails with 401.
    #    No exception is raised, so check the tool result, not the model's answer.
    r = await run("wrong-key", "Extract https://example.com.")
    assert any(err and ("401" in out or "UNAUTHORIZED" in out) for err, out in r["results"]), r["results"]
    print("OK wrong key: tool error 401")


if __name__ == "__main__":
    anyio.run(main)
