"""Recipe: Google ADK agent + Geonode MCP.

The agent gets every Geonode tool over streamable HTTP, with your Geonode API key in the
X-Api-Key header. Your process calls Geonode, so the key stays on your machine.

    pip install -r requirements.txt
    export GEONODE_API_KEY=...
    export GOOGLE_API_KEY=...                       # Gemini (default model)
    # or: export MODEL=openai/gpt-5.4-mini OPENAI_API_KEY=...   (any LiteLLM model)
    python adk_mcp.py
"""
import asyncio
import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams
from google.genai import types

URL = "https://mcp.geonode.com/mcp"
EXPECTED_TOOLS = {"extract", "job", "crawl", "search"}  # a sample of what the server lists
MODEL = os.environ.get("MODEL", "gemini-flash-latest")


def geonode_toolset(api_key: str) -> McpToolset:
    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=URL,
            headers={"X-Api-Key": api_key},
        ),
    )


async def run(api_key: str, prompt: str):
    """Run one prompt; return the tool names listed, (tool, output) pairs and the final text."""
    toolset = geonode_toolset(api_key)
    agent = Agent(
        # Plain names go to Gemini; "provider/model" names go through LiteLLM.
        model=LiteLlm(model=MODEL) if "/" in MODEL else MODEL,
        name="web_data_agent",
        instruction="Use the Geonode tools to read and search the web.",
        tools=[toolset],
    )
    try:
        listed = {t.name for t in await toolset.get_tools()}
        runner = InMemoryRunner(agent=agent)
        session = await runner.session_service.create_session(app_name=runner.app_name, user_id="user")
        message = types.Content(role="user", parts=[types.Part(text=prompt)])
        calls, text = [], ""
        async for event in runner.run_async(user_id="user", session_id=session.id, new_message=message):
            for part in (event.content.parts or []) if event.content else []:
                if part.function_response:
                    calls.append((part.function_response.name, str(part.function_response.response)))
                if part.text and event.is_final_response():
                    text += part.text
        await runner.close()
        return listed, calls, text
    finally:
        await toolset.close()


async def main() -> None:
    key = os.environ["GEONODE_API_KEY"]

    # 1. Happy path: the agent picks a Geonode tool and the page content reaches it.
    listed, calls, text = await run(key, "Extract https://example.com as markdown and quote one sentence from it.")
    assert EXPECTED_TOOLS <= listed, listed
    assert any("Example Domain" in out or "documentation examples" in out for _, out in calls), calls
    print("OK tools listed")
    print("OK extract:", text[:100].replace("\n", " "))

    # 2. Wrong key: no exception; the call returns "UNAUTHORIZED: Invalid API key" and the model
    #    answers anyway. Check the tool output yourself.
    _, calls, _ = await run("wrong-key", "Extract https://example.com.")
    assert any("UNAUTHORIZED" in out for _, out in calls), calls
    print("OK wrong key: tool error UNAUTHORIZED")


if __name__ == "__main__":
    asyncio.run(main())
