import hashlib
import hmac
from app.config import BASE_URL, WEBHOOK_SECRET
from app.store import create_order


def create_payment_link(plan_key: str, phone: str) -> str:
    order = create_order(phone, plan_key)
    return f"{BASE_URL}/mock-checkout/{order['order_id']}"


def sign_payload(raw_bytes: bytes) -> str:
    return hmac.new(WEBHOOK_SECRET.encode(), raw_bytes, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, received_sig: str) -> bool:
    expected_sig = sign_payload(raw_body)
    return hmac.compare_digest(expected_sig, received_sig)