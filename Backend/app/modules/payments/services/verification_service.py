"""Server side verification of online payments.

Callbacks and IPN messages come over the internet and anyone can send them. They are only
a hint that something happened. The status is changed after asking SSLCommerz ourselves.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.integrations.payments.sslcommerz.schemas import ValidationResult
from app.integrations.payments.sslcommerz.service import SSLCommerzGateway
from app.modules.notifications.services import events
from app.modules.payments.models import Payment, PaymentGateway, PaymentStatus
from app.modules.payments.repositories.payment_repository import PaymentRepository
from app.modules.payments.services.payment_rules import SETTLED_STATUSES, can_change
from app.modules.payments.services.settlement import apply_successful_payment

logger = logging.getLogger(__name__)

REJECTED_BY_ADMIN = "rejected_by_admin"


def mismatch_reason(payment: Payment, result: ValidationResult) -> str | None:
    """Compare what the gateway confirmed with our own record."""
    if result.tran_id != payment.transaction_id:
        return "transaction_mismatch"
    if result.currency_type != payment.currency:
        return "currency_mismatch"
    if result.currency_amount != payment.amount or result.amount != payment.amount:
        return "amount_mismatch"
    return None


class VerificationService:
    def __init__(self, session: AsyncSession, gateway: SSLCommerzGateway) -> None:
        self.session = session
        self.payments = PaymentRepository(session)
        self.gateway = gateway

    async def confirm(self, transaction_id: str, val_id: str) -> Payment:
        """Handle a success message. Safe to call many times for the same payment."""
        payment = await self._lock(transaction_id)
        if payment.status in SETTLED_STATUSES or payment.validation_status == REJECTED_BY_ADMIN:
            await self.session.commit()  # already handled, just release the lock
            return payment

        result = await self.gateway.validate(val_id)
        if not result.is_successful:
            # fake val_id diye keu jate asol payment fail korate na pare, status bodlai na
            logger.warning("Unconfirmed success message for payment %s", payment.id)
            await self.session.commit()
            return payment

        reason = mismatch_reason(payment, result)
        if reason == "transaction_mismatch":
            # a valid val_id of some other payment: ignore it completely
            logger.warning("val_id of another transaction sent for payment %s", payment.id)
        elif reason or result.risk_level == "1":
            # money may have moved, so a person has to look at it
            logger.warning("Payment %s needs review: %s", payment.id, reason or "high risk")
            if can_change(payment.status, PaymentStatus.PROCESSING):
                payment.status = PaymentStatus.PROCESSING
            payment.validation_status = reason or "risk_review"
            payment.validation_id = val_id
            await events.payment_needs_review(self.session, payment)
        else:
            payment.validation_id = val_id
            payment.validation_status = result.status
            payment.gateway_transaction_id = result.bank_tran_id
            payment.method = result.card_type[:50] if result.card_type else None
            await apply_successful_payment(self.session, payment)

        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def close_unpaid(self, transaction_id: str, new_status: PaymentStatus) -> Payment:
        """Handle a fail or cancel message, after checking the gateway has no success."""
        payment = await self.get_online_payment(transaction_id)
        if payment.status in SETTLED_STATUSES:
            return payment

        val_ids = await self.gateway.find_successful_val_ids(transaction_id)
        if val_ids:
            return await self.confirm(transaction_id, val_ids[0])

        payment = await self._lock(transaction_id)
        if payment.status == PaymentStatus.PENDING:
            payment.status = new_status
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def synchronize(self, payment: Payment) -> Payment:
        """Ask the gateway about a payment whose callback may have been lost."""
        if payment.gateway != PaymentGateway.SSLCOMMERZ or payment.status in SETTLED_STATUSES:
            return payment

        val_ids = await self.gateway.find_successful_val_ids(payment.transaction_id)
        if not val_ids:
            return payment
        return await self.confirm(payment.transaction_id, val_ids[0])

    async def get_online_payment(self, transaction_id: str) -> Payment:
        payment = await self.payments.get_by_transaction_id(transaction_id)
        if payment is None or payment.gateway != PaymentGateway.SSLCOMMERZ:
            raise NotFoundError("Payment not found")
        return payment

    async def _lock(self, transaction_id: str) -> Payment:
        payment = await self.payments.lock_by_transaction_id(transaction_id)
        if payment is None or payment.gateway != PaymentGateway.SSLCOMMERZ:
            raise NotFoundError("Payment not found")
        return payment
