import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.database import Lead, Message, Order, SessionLocal


def _to_lead_dict(lead: Lead) -> dict:
    return {
        "phone": lead.phone,
        "status": lead.status,
        "plan": lead.plan,
        "payment_link": lead.payment_link,
        "ai_enabled": lead.ai_enabled,
        "messages": [{"sender": m.sender, "text": m.text} for m in lead.messages],
    }


def _to_order_dict(order: Order) -> dict:
    return {
        "order_id": order.order_id,
        "phone": order.phone,
        "plan": order.plan,
        "paid": order.paid,
    }


def _ensure_lead(db: Session, phone: str) -> Lead:
    lead = db.get(Lead, phone)
    if not lead:
        lead = Lead(phone=phone)
        db.add(lead)
        db.flush()
    return lead


def get_lead(phone: str) -> dict | None:
    with SessionLocal() as db:
        stmt = select(Lead).options(joinedload(Lead.messages)).where(Lead.phone == phone)
        lead = db.execute(stmt).unique().scalar_one_or_none()
        return _to_lead_dict(lead) if lead else None


def get_or_create_lead(phone: str) -> dict:
    existing = get_lead(phone)
    if existing:
        return existing

    with SessionLocal() as db:
        lead = Lead(phone=phone)
        db.add(lead)
        db.commit()
        return {
            "phone": lead.phone,
            "status": lead.status,
            "plan": lead.plan,
            "payment_link": lead.payment_link,
            "ai_enabled": lead.ai_enabled,
            "messages": [],
        }


def list_leads() -> list[dict]:
    with SessionLocal() as db:
        stmt = select(Lead).options(joinedload(Lead.messages)).order_by(Lead.created_at.desc())
        leads = db.execute(stmt).unique().scalars().all()
        return [_to_lead_dict(lead) for lead in leads]


def add_message(phone: str, sender: str, text: str) -> None:
    with SessionLocal() as db:
        _ensure_lead(db, phone)
        db.add(Message(phone=phone, sender=sender, text=text))
        db.commit()


def update_lead_payment(phone: str, plan_key: str, payment_link: str) -> None:
    with SessionLocal() as db:
        lead = _ensure_lead(db, phone)
        lead.status = "payment_pending"
        lead.plan = plan_key
        lead.payment_link = payment_link
        db.commit()


def toggle_lead_ai(phone: str) -> dict | None:
    with SessionLocal() as db:
        stmt = select(Lead).options(joinedload(Lead.messages)).where(Lead.phone == phone)
        lead = db.execute(stmt).unique().scalar_one_or_none()
        if not lead:
            return None
        lead.ai_enabled = not lead.ai_enabled
        db.commit()
        return _to_lead_dict(lead)


def create_order(phone: str, plan_key: str) -> dict:
    with SessionLocal() as db:
        _ensure_lead(db, phone)
        order = Order(
            order_id=f"plink_{uuid.uuid4().hex[:8]}",
            phone=phone,
            plan=plan_key,
            paid=False,
        )
        db.add(order)
        db.commit()
        return _to_order_dict(order)


def get_order(order_id: str) -> dict | None:
    with SessionLocal() as db:
        order = db.get(Order, order_id)
        return _to_order_dict(order) if order else None


def mark_order_paid(order_id: str) -> dict | None:
    with SessionLocal() as db:
        order = db.get(Order, order_id)
        if not order:
            return None
        order.paid = True
        lead = db.get(Lead, order.phone)
        if lead:
            lead.status = "paid"
        db.commit()
        return _to_order_dict(order)