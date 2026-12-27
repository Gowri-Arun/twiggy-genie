import asyncio
import os

os.environ["DATABASE_URL"] = "sqlite:///./test_twiggy.db"

import httpx
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.database import Base, engine
from app.main import app
from app.mcp_server import mcp, mcp_allowed_hosts
from app.genie import MCPClient
from app.seed import seed_catalogue


def fresh_client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        from sqlalchemy.orm import Session
        seed_catalogue(Session(bind=connection))
    return TestClient(app)


def signup(client, email, **overrides):
    body = {"email": email, "password": "correct-horse-battery", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 5000}
    body.update(overrides)
    response = client.post("/api/auth/signup", json=body)
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


async def mcp_session(token):
    def client_factory(**kwargs):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000", **kwargs)

    return streamablehttp_client(
        "http://localhost:8000/mcp",
        headers={"Authorization": f"Bearer {token}"},
        httpx_client_factory=client_factory,
    )


async def invoke(token, tool, arguments=None):
    async with await mcp_session(token) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool, arguments or {})
            assert not result.isError
            return result.structuredContent


def test_mcp_discovery_auth_and_safe_catalogue_access():
    client = fresh_client()
    evaluation = client.post("/api/eval/token", json={"diet": "veg", "allergens": ["dairy"], "city": "Bengaluru", "budget": 5000})
    assert evaluation.status_code == 200
    token = evaluation.json()["token"]
    user_a = signup(client, "a@example.com")
    user_b = signup(client, "b@example.com")
    allergic = signup(client, "allergic@example.com", allergens=["nuts"])

    async def scenario():
        async with mcp.session_manager.run():
            async with await mcp_session(token) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    by_name = {tool.name: tool for tool in tools.tools}
                    assert set(by_name) == {"search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order", "place_order", "track_order", "cancel_order"}
                    assert "dish_id" in by_name["add_to_cart"].inputSchema["properties"]
                    result = await session.call_tool("get_menu", {"restaurant_id": "R001"})
                    assert result.structuredContent["ok"] is True
                    assert all("dairy" not in item["allergens"] for item in result.structuredContent["data"]["items"])

            agent_mcp = MCPClient(token, "http://localhost:8000/mcp", httpx_client_factory=lambda **kwargs: httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000", **kwargs))
            assert (await agent_mcp.call("view_cart"))["ok"] is True
            assert "view_cart" in agent_mcp.discovered

            diet = await invoke(user_a, "add_to_cart", {"dish_id": "D0002", "quantity": 1})
            assert diet["ok"] is False and diet["error"]["code"] == "DIET_VIOLATION"
            allergen = await invoke(allergic, "add_to_cart", {"dish_id": "D0003", "quantity": 1})
            assert allergen["ok"] is False and allergen["error"]["code"] == "ALLERGEN_VIOLATION"
            added = await invoke(user_a, "add_to_cart", {"dish_id": "D0001", "quantity": 1})
            assert added["ok"] is True and added["data"]["total"] == 343
            assert (await invoke(user_b, "view_cart"))["data"]["items"] == []

            preview = await invoke(user_a, "preview_order")
            confirmation_id = preview["data"]["confirmation_id"]
            foreign = await invoke(user_b, "place_order", {"confirmation_id": confirmation_id})
            assert foreign["ok"] is False and foreign["error"]["code"] == "INVALID_CONFIRMATION"
            placed = await invoke(user_a, "place_order", {"confirmation_id": confirmation_id})
            assert placed["ok"] is True
            replay = await invoke(user_a, "place_order", {"confirmation_id": confirmation_id})
            assert replay["ok"] is False and replay["error"]["code"] == "INVALID_CONFIRMATION"
            order_id = placed["data"]["id"]
            foreign_track = await invoke(user_b, "track_order", {"order_id": order_id})
            assert foreign_track["ok"] is False and foreign_track["error"]["code"] == "NOT_FOUND"
            tracked = await invoke(user_a, "track_order", {"order_id": order_id})
            assert tracked["ok"] is True and tracked["data"]["status"] == "PLACED"
            cancelled = await invoke(user_a, "cancel_order", {"order_id": order_id})
            assert cancelled["ok"] is True and cancelled["data"]["status"] == "CANCELLED"

    asyncio.run(scenario())

    response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}})
    assert response.status_code == 401
    response = client.post("/mcp", headers={"Authorization": "Bearer invalid"}, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}})
    assert response.status_code == 401


def test_mcp_public_host_allowlist_preserves_local_hosts(monkeypatch):
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "twiggy-genie-api-g8zh.onrender.com")
    assert mcp_allowed_hosts() == ["127.0.0.1:*", "localhost:*", "[::1]:*", "twiggy-genie-api-g8zh.onrender.com"]
