from pathlib import Path

from langchain.mcp import MCPAdapter


async def main() -> None:
    async with MCPAdapter(target=Path()) as mcp:
        tools = await mcp.list_tools()

        for tool in tools:
            print(tool.name)


# mcp = FastMCP(name="math_server")
# @mcp.tool
# def add(a: int, b: int) ->int:
#     ""
#     return a + b

if __name__ == "__main__":
    mcp.run()
