import json
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from app.config import PLANS
from app.services.payments import sign_payload, verify_signature
from app.store import add_message, get_order, mark_order_paid

router = APIRouter()


@router.get("/mock-checkout/{order_id}", response_class=HTMLResponse)
def mock_checkout(order_id: str):
    order = get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    plan = PLANS[order["plan"]]
    payload_str = json.dumps(
        {
            "event": "payment_link.paid",
            "order_id": order_id,
            "phone": order["phone"],
            "plan": order["plan"],
        },
        separators=(",", ":"),
    )
    signature = sign_payload(payload_str.encode())

    return f"""
    <html>
      <body style="font-family:sans-serif;max-width:420px;margin:60px auto;padding:24px;border:1px solid #ddd;border-radius:12px;">
        <h2>CloseLoop Test Checkout</h2>
        <p><b>Plan:</b> {plan['name']}</p>
        <p><b>Amount:</b> ₹{plan['price']}</p>
        <p><b>Customer:</b> {order['phone']}</p>
        <button id="payBtn" style="padding:12px 20px;background:#2563eb;color:white;border:none;border-radius:8px;cursor:pointer;font-size:16px;">
          Simulate Successful Payment
        </button>
        <p id="msg" style="margin-top:16px;font-weight:bold;"></p>
        <script>
          const rawBody = {json.dumps(payload_str)};
          const signature = {json.dumps(signature)};
          document.getElementById("payBtn").onclick = async () => {{
            const res = await fetch("/webhooks/razorpay", {{
              method: "POST",
              headers: {{ "Content-Type": "application/json", "X-Razorpay-Signature": signature }},
              body: rawBody
            }});
            const data = await res.json();
            document.getElementById("msg").innerText = "Webhook Response: " + JSON.stringify(data);
          }};
        </script>
      </body>
    </html>
    """


@router.post("/webhooks/razorpay")
async def razorpay_webhook(request: Request):
    raw_body = await request.body()
    received_sig = request.headers.get("X-Razorpay-Signature", "")

    if not verify_signature(raw_body, received_sig):
        raise HTTPException(status_code=400, detail="Invalid Razorpay signature")

    event = json.loads(raw_body)
    order = get_order(event.get("order_id", ""))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order["paid"]:
        return {"status": "already_processed"}

    mark_order_paid(order["order_id"])
    add_message(
        order["phone"],
        "ai",
        f"Payment received for {PLANS[order['plan']]['name']}! Your account is now active.",
    )
    return {"status": "ok", "lead_status": "paid"}