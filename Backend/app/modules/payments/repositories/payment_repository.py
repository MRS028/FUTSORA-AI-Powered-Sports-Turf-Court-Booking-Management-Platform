"""Database queries for payments."""

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.payments.models import Payment, PaymentGateway, PaymentStatus


class PaymentFilters(BaseModel):
    """Query parameters of the payment list."""

    status: PaymentStatus | None = None
    gateway: PaymentGateway | None = None
    booking_id: int | None = None
    user_id: int | None = None


class PaymentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, payment_id: int) -> Payment | None:
        return await self.session.get(Payment, payment_id)

    async def get_by_transaction_id(self, transaction_id: str) -> Payment | None:
        statement = select(Payment).where(Payment.transaction_id == transaction_id)
        return await self.session.scalar(statement)

    async def lock_by_transaction_id(self, transaction_id: str) -> Payment | None:
        # duita callback eksathe ashle ekta opekkha korbe, tarpor notun status dekhbe
        statement = (
            select(Payment)
            .where(Payment.transaction_id == transaction_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(statement)

    async def list_payments(
        self, offset: int, limit: int, filters: PaymentFilters
    ) -> tuple[list[Payment], int]:
        statement = select(Payment).order_by(Payment.id.desc())
        if filters.status is not None:
            statement = statement.where(Payment.status == filters.status)
        if filters.gateway is not None:
            statement = statement.where(Payment.gateway == filters.gateway)
        if filters.booking_id is not None:
            statement = statement.where(Payment.booking_id == filters.booking_id)
        if filters.user_id is not None:
            statement = statement.where(Payment.user_id == filters.user_id)
        return await paginate(self.session, statement, offset, limit)

    def add(self, payment: Payment) -> None:
        self.session.add(payment)
