"""
Thin wrapper around the Stripe SDK for subscription management.
"""

import stripe
from app.core.config import settings

stripe.api_key = settings.STRIPE_SECRET_KEY

PLAN_LIMITS = {
    "starter": {"cert_limit": 25, "amount_cents": 4900},
    "professional": {"cert_limit": 100, "amount_cents": 9900},
    "business": {"cert_limit": 500, "amount_cents": 19900},
    "enterprise": {"cert_limit": 999999, "amount_cents": 49900},
}

PLAN_PRICE_IDS = {
    "starter": settings.STRIPE_PRICE_STARTER,
    "professional": settings.STRIPE_PRICE_PROFESSIONAL,
    "business": settings.STRIPE_PRICE_BUSINESS,
    "enterprise": settings.STRIPE_PRICE_ENTERPRISE,
}


def create_customer(email: str, name: str, org_id: str) -> stripe.Customer:
    return stripe.Customer.create(
        email=email,
        name=name,
        metadata={"org_id": str(org_id)},
    )


def create_checkout_session(
    customer_id: str,
    plan: str,
    success_url: str,
    cancel_url: str,
) -> stripe.checkout.Session:
    price_id = PLAN_PRICE_IDS.get(plan)
    if not price_id:
        raise ValueError(f"Unknown plan: {plan}")

    return stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=success_url,
        cancel_url=cancel_url,
        subscription_data={"trial_period_days": 14},
    )


def create_portal_session(customer_id: str, return_url: str) -> stripe.billing_portal.Session:
    return stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=return_url,
    )


def construct_webhook_event(payload: bytes, sig_header: str) -> stripe.Event:
    return stripe.Webhook.construct_event(
        payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
    )
