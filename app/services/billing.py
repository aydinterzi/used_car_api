"""Stripe billing and subscription management."""

from app.config import settings
from app.database import get_db

# Lazy init to avoid import errors when Stripe not configured
_stripe = None


def get_stripe():
    global _stripe
    if _stripe is None:
        try:
            import stripe
            if settings.stripe_secret_key:
                stripe.api_key = settings.stripe_secret_key
            _stripe = stripe
        except ImportError:
            _stripe = None
    return _stripe


def create_checkout_session(email: str, price_id: str, success_url: str, cancel_url: str):
    """Create Stripe Checkout session for subscription."""
    stripe = get_stripe()
    if not stripe or not settings.stripe_secret_key:
        return None
    session = stripe.checkout.Session.create(
        customer_email=email,
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="subscription",
        success_url=success_url,
        cancel_url=cancel_url,
    )
    return session


def create_customer_portal_session(stripe_customer_id: str, return_url: str):
    """Create Stripe Customer Portal session."""
    stripe = get_stripe()
    if not stripe or not settings.stripe_secret_key:
        return None
    session = stripe.billing_portal.Session.create(
        customer=stripe_customer_id,
        return_url=return_url,
    )
    return session


def handle_subscription_created(session: dict) -> None:
    """Update api_keys when subscription is created."""
    customer_id = session.get("customer")
    subscription_id = session.get("subscription")
    customer_email = (
        session.get("customer_email")
        or session.get("customer_details", {}).get("email")
    )
    if not customer_id or not subscription_id:
        return
    stripe = get_stripe()
    if not stripe:
        return
    sub = stripe.Subscription.retrieve(subscription_id)
    price_id = sub["items"]["data"][0]["price"]["id"]
    plan = "basic" if price_id == settings.stripe_basic_price_id else "pro"
    db = get_db()
    if customer_email:
        db.table("api_keys").update({
            "stripe_customer_id": customer_id,
            "stripe_subscription_id": subscription_id,
            "plan": plan,
        }).eq("email", customer_email).execute()


def handle_subscription_updated(subscription: dict) -> None:
    """Update plan when subscription changes."""
    stripe = get_stripe()
    if not stripe:
        return
    customer_id = subscription.get("customer")
    if not customer_id:
        return
    db = get_db()
    result = db.table("api_keys").select("id").eq("stripe_customer_id", customer_id).execute()
    if not result.data:
        return
    status = subscription.get("status")
    if status == "canceled" or status == "unpaid":
        plan = "free"
    else:
        price_id = subscription["items"]["data"][0]["price"]["id"]
        plan = "basic" if price_id == settings.stripe_basic_price_id else "pro"
    db.table("api_keys").update({
        "plan": plan,
        "stripe_subscription_id": subscription.get("id"),
    }).eq("stripe_customer_id", customer_id).execute()


def handle_subscription_deleted(subscription: dict) -> None:
    """Downgrade to free when subscription deleted."""
    customer_id = subscription.get("customer")
    if not customer_id:
        return
    db = get_db()
    db.table("api_keys").update({
        "plan": "free",
        "stripe_subscription_id": None,
    }).eq("stripe_customer_id", customer_id).execute()
