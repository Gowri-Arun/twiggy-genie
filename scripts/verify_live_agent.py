"""Run a disposable live Gemini -> Genie -> MCP checkout verification.

Start the application first, then run this script from PowerShell. It never
prints bearer tokens or reads .env; the server alone owns provider credentials.
"""

import os

import httpx


BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def request(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError(f"{path} failed with HTTP {response.status_code}: {response.text[:500]}")
    return response.json()


def chat(client, headers, message, conversation_id=None):
    body = {"message": message}
    if conversation_id:
        body["conversation_id"] = conversation_id
    result = request(client, "POST", "/api/genie/chat", headers=headers, json=body)
    if "error" in result:
        raise RuntimeError(f"agent failure: {result['error']}")
    return result


with httpx.Client(base_url=BASE_URL, timeout=70) as client:
    token = request(client, "POST", "/api/eval/token", json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 5000})["token"]
    headers = {"Authorization": f"Bearer {token}"}

    discovery = chat(client, headers, "Recommend vegetarian restaurants in Bengaluru")
    conversation_id = discovery["conversation_id"]
    menu = chat(client, headers, "Show menu for restaurant R001", conversation_id)
    cart = chat(client, headers, "Add dish D0001 to my cart", conversation_id)
    preview = chat(client, headers, "Create an order preview", conversation_id)
    order = chat(client, headers, "confirm", conversation_id)

    results = {"discovery": discovery, "menu": menu, "cart": cart, "preview": preview, "order": order}
    expected_tools = {
        "discovery": "search_restaurants", "menu": "get_menu", "cart": "add_to_cart",
        "preview": "preview_order", "order": "place_order",
    }
    for step, tool in expected_tools.items():
        calls = [event["tool"] for event in results[step].get("events", [])]
        if tool not in calls:
            raise RuntimeError(f"{step} did not invoke {tool}; observed {calls}")
    if order["answer"]["status"] != "ordered":
        raise RuntimeError(f"order did not complete: {order['answer']}")

    # Deliberately omit tokens and catalogue bodies while retaining audit metrics.
    print({step: {"status": value["answer"]["status"], "tools": value["events"], "instrumentation": value["instrumentation"]} for step, value in results.items()})
    print({"order_id": order["answer"]["result"]["data"]["id"], "total": order["answer"]["result"]["data"]["total"], "final_status": order["answer"]["result"]["data"]["status"]})
