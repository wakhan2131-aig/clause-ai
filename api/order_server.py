# import psycopg
# from fastapi import FastMCP

# from app.core.config import get_settings

# mcp = FastMCP(name="order-server")
# settings = get_settings

# @mcp.tool
# def get_order(order_id: str) -> None:
#     "Get status of one order by its order number, like Scom20261001"
#     with psycopg.connect(conninfo=settings.database_uri) as conn:
#         row = conn.execute(
#             query="Select * FROM order WHERE id= %s", params=(order_id,)
#         ).fetchone()
#     if row is None:
#         return{"error": "order not found"}
#     return{"order_id": row[o], "order_status": row[1]}
# if __name__=="__main__":
#     mcp.run()


import psycopg
from fastmcp import FastMCP

from app.core.config import get_settings

mcp = FastMCP(name="order-server")
settings = get_settings()


@mcp.tool
def get_order(order_id: str) -> dict:
    """Get status of one order by its order number, like Scom20261001."""

    with psycopg.connect(conninfo=settings.database_uri) as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = %s", (order_id,)).fetchone()

    if row is None:
        return {"error": "order not found"}

    return {"order_id": row[0], "order_status": row[1]}


@mcp.tool
def cancel_order() -> None:
    pass


if __name__ == "__main__":
    mcp.run()
