from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.config import PLANS
from app.services.ai import generate_sales_reply
from app.services.payments import create_payment_link
from app.services.rag import search_brochure
from app.store import (
    add_message,
    get_lead,
    get_or_create_lead,
    list_leads,
    toggle_lead_ai,
    update_lead_payment,
)

router = APIRouter()


class ChatRequest(BaseModel):
    phone: str = "9999999999"
    message: str


class HumanReplyRequest(BaseModel):
    message: str


@router.post("/chat")
def chat(req: ChatRequest):
    # Save message first, then read lead (keeps history fresh for Postgres later)
    add_message(req.phone, "customer", req.message)
    lead = get_or_create_lead(req.phone)

    if not lead["ai_enabled"]:
        return {"reply": None, "status": lead["status"], "payment_link": None}

    context = search_brochure(req.message)
    ai_data = generate_sales_reply(lead["messages"], context)

    reply = ai_data["reply"]
    buy_plan = ai_data.get("buy_plan")
    payment_link = None
    status = lead["status"]

    if buy_plan in PLANS:
        payment_link = create_payment_link(buy_plan, req.phone)
        update_lead_payment(req.phone, buy_plan, payment_link)
        status = "payment_pending"
        reply = f"{reply}\n\nPay ₹{PLANS[buy_plan]['price']} here: {payment_link}"

    add_message(req.phone, "ai", reply)
    return {"reply": reply, "status": status, "payment_link": payment_link}


@router.get("/leads")
def get_leads():
    return list_leads()


@router.post("/leads/{phone}/toggle-ai")
def toggle_ai(phone: str):
    lead = toggle_lead_ai(phone)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"phone": phone, "ai_enabled": lead["ai_enabled"]}


@router.post("/leads/{phone}/human-reply")
def human_reply(phone: str, req: HumanReplyRequest):
    if not get_lead(phone):
        raise HTTPException(status_code=404, detail="Lead not found")
    add_message(phone, "human", req.message)
    return {"status": "sent"}