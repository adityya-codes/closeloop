import json
import logging
from openai import OpenAI
from app.config import GROQ_API_KEY, PLANS

logger = logging.getLogger(__name__)

groq_client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_API_KEY,
    timeout=20.0,
)

_FALLBACK_REPLY = {
    "reply": "I'm having trouble connecting right now. Please try again in a moment, or ask to speak with a human agent.",
    "buy_plan": None,
}


def generate_sales_reply(history: list[dict], context: str) -> dict:
    system_prompt = f"""You are a concise, helpful sales assistant for CloseLoop AI.
You may respond naturally to simple greetings, and for ALL product, pricing, integration, security, refund, or support questions you MUST answer ONLY using COMPANY DATA below. Never invent prices, discounts, or features.
If COMPANY DATA does not contain the answer, clearly say you don't have that information and offer to connect a human specialist.

Return valid JSON ONLY in this exact format:
{{"reply": "your helpful message", "buy_plan": null}}

Set "buy_plan" to "starter", "pro", or "enterprise" ONLY when the customer clearly says they want to buy, pay, or subscribe to that plan. Otherwise set it to null.

COMPANY DATA:
{context}"""

    # Sliding window: send only the last 6 messages so the AI remembers context without blowing token limits
    recent_messages = [
        {
            "role": "user" if m["sender"] == "customer" else "assistant",
            "content": m["text"],
        }
        for m in history[-6:]
    ]

    messages = [{"role": "system", "content": system_prompt}, *recent_messages]

    try:
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-20b",
            response_format={"type": "json_object"},
            messages=messages,
        )
        content = response.choices[0].message.content or ""
        parsed = json.loads(content)
    except Exception as exc:
        logger.warning("LLM call or JSON parse failed: %s", exc)
        return dict(_FALLBACK_REPLY)

    reply = parsed.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        return dict(_FALLBACK_REPLY)

    buy_plan = parsed.get("buy_plan")
    if buy_plan not in PLANS:
        buy_plan = None

    return {"reply": reply.strip(), "buy_plan": buy_plan}
