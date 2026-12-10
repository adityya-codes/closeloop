from types import SimpleNamespace
import json
from unittest.mock import patch

from app.services.ai import generate_sales_reply
from app.services.payments import sign_payload, verify_signature
from app.services.rag import search_brochure, similarity


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_rag_similarity_and_search_brochure():
    assert similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert similarity([0.0, 0.0], [1.0, 0.0]) == 0.0

    plans_context = search_brochure("how many plans do you have?")
    assert "Starter Plan" in plans_context
    assert "Pro Plan" in plans_context
    assert "Enterprise Plan" in plans_context

    security_context = search_brochure("How do you handle security and HMAC?")
    assert "HMAC-SHA256" in security_context

    assert search_brochure("weather forecast tomorrow") == "NO RELEVANT INFO FOUND."


def test_rag_falls_back_to_keyword_search_on_embedding_error():
    with patch("app.services.rag.get_vector", side_effect=RuntimeError("429 rate limit")):
        context = search_brochure("refund policy")
    assert "7-day no-questions-asked refund" in context


def test_ai_handles_failures_bad_json_and_invalid_buy_plan():
    history = [{"sender": "customer", "text": "Hi"}]

    with patch("app.services.ai.groq_client.chat.completions.create", side_effect=RuntimeError("timeout")):
        res = generate_sales_reply(history, "NO RELEVANT INFO FOUND.")
    assert res["buy_plan"] is None
    assert "trouble connecting" in res["reply"].lower()

    bad_json_resp = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="not json"))])
    with patch("app.services.ai.groq_client.chat.completions.create", return_value=bad_json_resp):
        res = generate_sales_reply(history, "NO RELEVANT INFO FOUND.")
    assert res["buy_plan"] is None
    assert "trouble connecting" in res["reply"].lower()

    hallucinated_plan_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"reply": "Pick gold!", "buy_plan": "gold"}'))]
    )
    with patch("app.services.ai.groq_client.chat.completions.create", return_value=hallucinated_plan_resp):
        res = generate_sales_reply(history, "Plans Overview")
    assert res == {"reply": "Pick gold!", "buy_plan": None}


def test_payment_signature_and_tamper_detection():
    payload = b'{"event":"payment_link.paid","order_id":"plink_12345678"}'
    sig = sign_payload(payload)
    assert verify_signature(payload, sig) is True
    assert verify_signature(b'{"event":"payment_link.paid","order_id":"plink_hacked"}', sig) is False
    assert verify_signature(payload, "wrong_signature") is False


def test_chat_inquiry_and_lead_persistence(client):
    with patch(
        "app.routes.chat.generate_sales_reply",
        return_value={"reply": "We offer Starter, Pro, and Enterprise plans.", "buy_plan": None},
    ):
        res = client.post(
            "/chat",
            json={"phone": "9876543210", "message": "How many plans do you have?"},
        )

    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "open"
    assert data["payment_link"] is None
    assert "Starter" in data["reply"]

    leads = client.get("/leads").json()
    assert len(leads) == 1
    assert leads[0]["phone"] == "9876543210"
    assert leads[0]["status"] == "open"
    assert [m["sender"] for m in leads[0]["messages"]] == ["customer", "ai"]


def test_chat_buy_intent_and_webhook_settlement(client):
    with patch(
        "app.routes.chat.generate_sales_reply",
        return_value={"reply": "Great choice! Here is your Pro Plan link.", "buy_plan": "pro"},
    ):
        chat_res = client.post(
            "/chat",
            json={"phone": "9876543210", "message": "I want to buy the Pro plan"},
        )

    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["status"] == "payment_pending"
    assert chat_data["payment_link"].startswith("http://127.0.0.1:8000/mock-checkout/plink_")

    order_id = chat_data["payment_link"].split("/")[-1]

    # Mock checkout page renders HTML
    checkout_res = client.get(f"/mock-checkout/{order_id}")
    assert checkout_res.status_code == 200
    assert "Pro Plan" in checkout_res.text

    # Invalid webhook signature is rejected
    payload_bytes = json.dumps(
        {
            "event": "payment_link.paid",
            "order_id": order_id,
            "phone": "9876543210",
            "plan": "pro",
        },
        separators=(",", ":"),
    ).encode()

    bad_res = client.post(
        "/webhooks/razorpay",
        content=payload_bytes,
        headers={"X-Razorpay-Signature": "invalid", "Content-Type": "application/json"},
    )
    assert bad_res.status_code == 400

    # Valid signed webhook marks lead as paid
    valid_sig = sign_payload(payload_bytes)
    ok_res = client.post(
        "/webhooks/razorpay",
        content=payload_bytes,
        headers={"X-Razorpay-Signature": valid_sig, "Content-Type": "application/json"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json() == {"status": "ok", "lead_status": "paid"}

    # Duplicate webhook is handled idempotently
    dup_res = client.post(
        "/webhooks/razorpay",
        content=payload_bytes,
        headers={"X-Razorpay-Signature": valid_sig, "Content-Type": "application/json"},
    )
    assert dup_res.status_code == 200
    assert dup_res.json() == {"status": "already_processed"}

    leads = client.get("/leads").json()
    assert leads[0]["status"] == "paid"
    assert "Payment received for Pro Plan!" in leads[0]["messages"][-1]["text"]


def test_human_takeover_pauses_ai_and_handles_missing_lead(client):
    assert client.post("/leads/0000000000/toggle-ai").status_code == 404
    assert client.post("/leads/0000000000/human-reply", json={"message": "hi"}).status_code == 404

    with patch(
        "app.routes.chat.generate_sales_reply",
        return_value={"reply": "Hello!", "buy_plan": None},
    ):
        client.post("/chat", json={"phone": "9999988888", "message": "Hi"})

    toggle_res = client.post("/leads/9999988888/toggle-ai")
    assert toggle_res.status_code == 200
    assert toggle_res.json() == {"phone": "9999988888", "ai_enabled": False}

    # Customer message while AI is paused should not trigger LLM
    with patch("app.routes.chat.generate_sales_reply") as mock_llm:
        paused_res = client.post("/chat", json={"phone": "9999988888", "message": "Need help"})
        mock_llm.assert_not_called()

    assert paused_res.status_code == 200
    assert paused_res.json()["reply"] is None

    human_res = client.post(
        "/leads/9999988888/human-reply",
        json={"message": "Aditya here, happy to help!"},
    )
    assert human_res.status_code == 200
    assert human_res.json() == {"status": "sent"}

    leads = client.get("/leads").json()
    assert leads[0]["messages"][-1] == {
        "sender": "human",
        "text": "Aditya here, happy to help!",
    }
