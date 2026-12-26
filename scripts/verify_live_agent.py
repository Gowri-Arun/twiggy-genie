"""Run a disposable live Gemini -> Genie -> MCP checkout verification.

Start the application first, then run this script from PowerShell. It never
prints bearer tokens or reads .env; the server alone owns provider credentials.
"""

import json
import os

import httpx


BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
EXPECTED_MODEL = os.getenv("EXPECTED_LLM_MODEL", "gemini-flash-lite-latest")


def request(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError(f"{path} failed with HTTP {response.status_code}: {response.text[:500]}")
    return response.json()


def chat(client, headers, message, conversation_id=None):
    body = {"message": message}
    if conversation_id:
        body["conversation_id"] = conversation_id
    parsed_events, result, current_event = [], None, None
    with client.stream("POST", "/api/genie/chat/stream", headers=headers, json=body) as response:
        status = response.status_code
        if status >= 400:
            result = {"raw": response.read().decode(errors="replace")[:500]}
        else:
            for line in response.iter_lines():
                if line.startswith("event: "):
                    current_event = line[7:]
                elif line.startswith("data: "):
                    value = json.loads(line[6:])
                    if current_event == "tool_call":
                        parsed_events.append(value)
                    elif current_event == "response":
                        result = value
    print({"message": message, "http_status": status, "assistant_response": result, "parsed_sse_events": parsed_events, "error": result.get("error") if isinstance(result, dict) else None})
    if status >= 400:
        raise RuntimeError(f"/api/genie/chat/stream failed with HTTP {status}: {str(result)[:500]}")
    if not isinstance(result, dict):
        raise RuntimeError("stream ended without a response event")
    if "error" in result:
        raise RuntimeError(f"agent failure: {result['error']}")
    result["events"] = parsed_events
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
    reported_model = discovery.get("instrumentation", {}).get("model")
    if reported_model != EXPECTED_MODEL:
        raise RuntimeError(f"running backend reported model {reported_model!r}; expected {EXPECTED_MODEL!r}. Restart it after updating .env.")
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
