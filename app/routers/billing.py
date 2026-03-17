"""Billing endpoints - Stripe Checkout and Customer Portal."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr
from app.config import settings
from app.services.billing import create_checkout_session, create_customer_portal_session
from app.middleware.api_key_auth import get_api_key_user
from app.database import get_db

router = APIRouter(prefix="/billing", tags=["billing"])


class CheckoutRequest(BaseModel):
    email: EmailStr
    plan: str  # "basic" or "pro"


@router.post("/checkout")
def create_checkout(
    req: CheckoutRequest,
    success_url: str = Query("https://yoursite.com/success"),
    cancel_url: str = Query("https://yoursite.com/cancel"),
):
    """Create Stripe Checkout session. Redirect user to session.url."""
    price_id = (
        settings.stripe_basic_price_id
        if req.plan == "basic"
        else settings.stripe_pro_price_id
    )
    if not price_id:
        return {"error": "Billing not configured"}
    session = create_checkout_session(
        email=req.email,
        price_id=price_id,
        success_url=success_url,
        cancel_url=cancel_url,
    )
    if not session:
        return {"error": "Stripe not configured"}
    return {"url": session.url, "session_id": session.id}


@router.get("/portal")
def customer_portal(
    return_url: str = Query("https://yoursite.com"),
    user=Depends(get_api_key_user),
):
    """Create Customer Portal session for managing subscription."""
    db = get_db()
    result = (
        db.table("api_keys")
        .select("stripe_customer_id")
        .eq("id", user["id"])
        .execute()
    )
    if not result.data or not result.data[0].get("stripe_customer_id"):
        return {"error": "No subscription found"}
    customer_id = result.data[0]["stripe_customer_id"]
    session = create_customer_portal_session(customer_id, return_url)
    if not session:
        return {"error": "Stripe not configured"}
    return {"url": session.url}
