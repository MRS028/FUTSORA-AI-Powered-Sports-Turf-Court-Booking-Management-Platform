"""Database queries for refunds and for payments that need attention."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.bookings.models import Booking
from app.modules.courts.models import Court
from app.modules.payments.models import (
    Payment,
    PaymentGateway,
    PaymentStatus,
    Refund,
    RefundStatus,
)
from app.modules.venues.models import Venue

# a refund that has not failed still holds its money, so it cannot be refunded again
OPEN_OR_DONE = (RefundStatus.REQUESTED, RefundStatus.PROCESSING, RefundStatus.REFUNDED)


class RefundRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, refund_id: int) -> Refund | None:
        return await self.session.get(Refund, refund_id)

    async def lock_payment(self, payment_id: int) -> Payment | None:
        # duijon admin eksathe refund dile ektu por por hisab hobe
        return await self.session.get(
            Payment, payment_id, with_for_update=True, populate_existing=True
        )

    async def total(self, payment_id: int, statuses: tuple[RefundStatus, ...]) -> Decimal:
        statement = select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.payment_id == payment_id, Refund.status.in_(statuses)
        )
        return Decimal(await self.session.scalar(statement) or 0)

    async def booking_money_held(self, booking_id: int) -> Decimal:
        """All money received for a booking minus what has been refunded or is being refunded."""
        received = await self.session.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.booking_id == booking_id,
                Payment.status.in_(
                    (
                        PaymentStatus.PAID,
                        PaymentStatus.PARTIALLY_REFUNDED,
                        PaymentStatus.REFUNDED,
                    )
                ),
            )
        )
        refunded = await self.session.scalar(
            select(func.coalesce(func.sum(Refund.amount), 0))
            .join(Payment, Refund.payment_id == Payment.id)
            .where(Payment.booking_id == booking_id, Refund.status.in_(OPEN_OR_DONE))
        )
        return Decimal(received or 0) - Decimal(refunded or 0)

    async def list_for_payment(
        self, payment_id: int, offset: int, limit: int
    ) -> tuple[list[Refund], int]:
        statement = select(Refund).where(Refund.payment_id == payment_id).order_by(Refund.id)
        return await paginate(self.session, statement, offset, limit)

    async def list_refunds(
        self, offset: int, limit: int, status: RefundStatus | None
    ) -> tuple[list[Refund], int]:
        statement = select(Refund).order_by(Refund.id.desc())
        if status is not None:
            statement = statement.where(Refund.status == status)
        return await paginate(self.session, statement, offset, limit)

    async def list_payments_needing_attention(
        self, offset: int, limit: int, stale_before: datetime
    ) -> tuple[list[Payment], int]:
        statement = (
            select(Payment)
            .where(
                or_(
                    Payment.status == PaymentStatus.PROCESSING,
                    Payment.validation_status == "needs_refund",
                    and_(
                        Payment.gateway == PaymentGateway.SSLCOMMERZ,
                        Payment.status == PaymentStatus.PENDING,
                        Payment.created_at < stale_before,
                    ),
                )
            )
            .order_by(Payment.id)
        )
        return await paginate(self.session, statement, offset, limit)

    def add(self, refund: Refund) -> None:
        self.session.add(refund)

    async def list_for_user(
        self, user_id: int, offset: int, limit: int, status: RefundStatus | None
    ) -> tuple[list[dict], int]:
        """Refunds of the payments this user made, newest first, with booking details."""
        statement = (
            select(
                Refund,
                Payment.amount.label("payment_amount"),
                Payment.method.label("payment_method"),
                Payment.booking_id.label("booking_id"),
                Court.name.label("court"),
                Venue.name.label("venue"),
                Booking.start_at.label("start_at"),
            )
            .join(Payment, Refund.payment_id == Payment.id)
            .join(Booking, Payment.booking_id == Booking.id)
            .join(Court, Booking.court_id == Court.id)
            .join(Venue, Court.venue_id == Venue.id)
            .where(Payment.user_id == user_id)
            .order_by(Refund.id.desc())
        )
        if status is not None:
            statement = statement.where(Refund.status == status)
        count = select(func.count()).select_from(statement.order_by(None).subquery())
        total = await self.session.scalar(count) or 0
        rows = (await self.session.execute(statement.offset(offset).limit(limit))).all()
        items = []
        for row in rows:
            refund = row.Refund
            items.append(
                {
                    "id": refund.id,
                    "amount": refund.amount,
                    "status": refund.status,
                    "reason": refund.reason,
                    "refund_transaction_id": refund.refund_transaction_id,
                    "created_at": refund.created_at,
                    "updated_at": refund.updated_at,
                    "payment_id": refund.payment_id,
                    "payment_amount": row.payment_amount,
                    "payment_method": row.payment_method,
                    "booking_id": row.booking_id,
                    "court": row.court,
                    "venue": row.venue,
                    "start_at": row.start_at,
                }
            )
        return items, total

    async def summary_for_user(self, user_id: int) -> tuple[Decimal, Decimal, int]:
        statement = (
            select(Refund.status, func.coalesce(func.sum(Refund.amount), 0), func.count())
            .join(Payment, Refund.payment_id == Payment.id)
            .where(Payment.user_id == user_id)
            .group_by(Refund.status)
        )
        refunded = in_progress = Decimal(0)
        failed = 0
        for status, amount, count in (await self.session.execute(statement)).all():
            if status == RefundStatus.REFUNDED:
                refunded = Decimal(amount)
            elif status == RefundStatus.FAILED:
                failed = count
            else:
                in_progress += Decimal(amount)
        return refunded, in_progress, failed
