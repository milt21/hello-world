import stripe
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.api.deps import get_current_user, require_admin
from app.models import User, Organization, Subscription
from app.schemas.subscription import SubscriptionRead
from app.services import stripe_service
from app.services.audit import create_audit_log

router = APIRouter()

FRONTEND_URL = "https://app.certguard.io"


class CheckoutRequest(BaseModel):
    plan: str


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    # Validate plan against known values before calling Stripe.
    plan = payload.plan
    if plan not in stripe_service.VALID_PLANS:
        raise HTTPException(status_code=400, detail=f"Invalid plan: {plan!r}")
    org = await db.get(Organization, current_user.organization_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    if not org.stripe_customer_id:
        customer = stripe_service.create_customer(
            email=current_user.email,
            name=org.name,
            org_id=str(org.id),
        )
        org.stripe_customer_id = customer.id
        await db.commit()

    session = stripe_service.create_checkout_session(
        customer_id=org.stripe_customer_id,
        plan=plan,
        success_url=f"{FRONTEND_URL}/billing?success=1",
        cancel_url=f"{FRONTEND_URL}/billing?canceled=1",
    )
    return {"checkout_url": session.url}


@router.post("/portal")
async def billing_portal(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, current_user.organization_id)
    if not org or not org.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No billing account found")

    portal = stripe_service.create_portal_session(
        customer_id=org.stripe_customer_id,
        return_url=f"{FRONTEND_URL}/billing",
    )
    return {"portal_url": portal.url}


@router.get("/subscription", response_model=SubscriptionRead)
async def get_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == current_user.organization_id)
    )
    sub = result.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="No subscription found")
    return sub


@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = stripe_service.construct_webhook_event(payload, sig_header)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    if event["type"] == "checkout.session.completed":
        await _handle_checkout_completed(event["data"]["object"], db)
    elif event["type"] in ("customer.subscription.updated", "customer.subscription.deleted"):
        await _handle_subscription_changed(event["data"]["object"], db)

    return {"ok": True}


async def _handle_checkout_completed(session: dict, db: AsyncSession) -> None:
    customer_id = session.get("customer")
    subscription_id = session.get("subscription")
    if not customer_id or not subscription_id:
        return

    org_result = await db.execute(
        select(Organization).where(Organization.stripe_customer_id == customer_id)
    )
    org = org_result.scalar_one_or_none()
    if not org:
        return

    stripe_sub = stripe.Subscription.retrieve(subscription_id)

    # Resolve plan from price_id (authoritative) rather than from metadata,
    # since metadata could be manipulated outside this app.
    price_id = (stripe_sub.get("items", {}).get("data", [{}]) or [{}])[0].get("price", {}).get("id", "")
    plan = stripe_service.plan_from_price_id(price_id)
    if not plan:
        # Fall back to metadata only if price_id lookup fails (e.g., test mode).
        plan = stripe_sub.get("metadata", {}).get("plan", "")
    if plan not in stripe_service.VALID_PLANS:
        plan = "professional"  # safe default; ops should investigate mismatches
    limits = stripe_service.PLAN_LIMITS[plan]

    sub_result = await db.execute(
        select(Subscription).where(Subscription.organization_id == org.id)
    )
    sub = sub_result.scalar_one_or_none()

    if sub:
        sub.stripe_subscription_id = subscription_id
        sub.stripe_price_id = price_id
        sub.plan = plan
        sub.status = "active"
        sub.amount_cents = limits["amount_cents"]
    else:
        sub = Subscription(
            organization_id=org.id,
            stripe_subscription_id=subscription_id,
            stripe_price_id=price_id,
            plan=plan,
            status="active",
            amount_cents=limits["amount_cents"],
        )
        db.add(sub)

    org.plan = plan
    org.cert_limit = limits["cert_limit"]
    await create_audit_log(db, org.id, None, "plan_change", "organization", str(org.id), {"plan": plan, "trigger": "checkout_completed"})
    await db.commit()


async def _handle_subscription_changed(stripe_sub: dict, db: AsyncSession) -> None:
    sub_result = await db.execute(
        select(Subscription).where(
            Subscription.stripe_subscription_id == stripe_sub["id"]
        )
    )
    sub = sub_result.scalar_one_or_none()
    if not sub:
        return

    new_status = stripe_sub["status"]
    sub.status = new_status
    sub.cancel_at_period_end = stripe_sub.get("cancel_at_period_end", False)

    # Revoke paid-tier access when the subscription is no longer active.
    # Without this, cancelled subscribers retain elevated cert_limit indefinitely.
    if new_status in ("canceled", "past_due", "unpaid"):
        org_result = await db.execute(
            select(Organization).where(Organization.id == sub.organization_id)
        )
        org = org_result.scalar_one_or_none()
        if org:
            starter = stripe_service.PLAN_LIMITS["starter"]
            org.plan = "starter"
            org.cert_limit = starter["cert_limit"]
            await create_audit_log(db, org.id, None, "plan_change", "organization", str(org.id), {"plan": "starter", "trigger": new_status})

    await db.commit()
