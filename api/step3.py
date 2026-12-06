import asyncio
from pathlib import Path

from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain.messages import HumanMessage

from app.core.config import get_settings
from app.llm.models import get_chat_model

# async def main() -> None:
#     async with MCPAdapter(target = Path("orders_server.py")) as mcp:
#         tools = await mcp.list_tools()
#         for tool in tools:
#             print(tool.name)

# TO CALL MANUALLY:
# async def main() -> None:
#     async with MCPAdapter(target = Path("orders_server.py")) as mcp:
#         tools = {tool.name: tool for tool in await mcp.list_tools()}
#         result = await tools["get_order"].ainvoke(input={"order_id": "Scom20261010"})
#         print(result)


# TO CALL WITH AGENT:
async def main() -> None:
    async with MCPAdapter(target=Path("orders_server.py")) as mcp:
        orders_mcp_tools = await mcp.list_tools()

        agent = create_agent(
            model=get_chat_model(settings=get_settings()),
            tools=orders_mcp_tools,
            system_prompt="You are a helpful order test agent",
        )

        query = "Where is my order 1224"
        result = await agent.ainvoke(input={"messages": [HumanMessage(content=query)]})
        print(result["messages"][-1].text)


if __name__ == "__main__":
    asyncio.run(main())
