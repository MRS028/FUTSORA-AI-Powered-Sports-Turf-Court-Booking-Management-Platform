"""Peak and off-peak price rules of a court."""

from datetime import time

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.modules.courts.models import PriceRule
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.courts.schemas.court import PriceRuleCreate, PriceRuleUpdate
from app.modules.venues.services.venue_service import to_minutes


def minute_range(start_time: time, end_time: time) -> tuple[int, int]:
    # end_time 00:00 mane diner shesh, tai 24 * 60
    end = to_minutes(end_time) or 24 * 60
    return to_minutes(start_time), end


def rules_overlap(first: PriceRule, second: PriceRule) -> bool:
    if first.day_type != second.day_type:
        return False
    first_start, first_end = minute_range(first.start_time, first.end_time)
    second_start, second_end = minute_range(second.start_time, second.end_time)
    return first_start < second_end and second_start < first_end


class PriceRuleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.courts = CourtRepository(session)

    async def list_rules(self, court_id: int) -> list[PriceRule]:
        if await self.courts.get_active(court_id) is None:
            raise NotFoundError("Court not found")
        return await self.courts.list_price_rules(court_id)

    async def create_rule(self, court_id: int, data: PriceRuleCreate) -> PriceRule:
        await self._lock_court(court_id)
        rule = PriceRule(court_id=court_id, **data.model_dump())
        await self._check_no_overlap(rule)
        self.courts.add(rule)
        await self.session.commit()
        await self.session.refresh(rule)
        return rule

    async def update_rule(self, rule_id: int, data: PriceRuleUpdate) -> PriceRule:
        rule = await self._get_rule(rule_id)
        await self._lock_court(rule.court_id)

        # merge old and new values first, then validate the result as a whole
        current = {
            "day_type": rule.day_type,
            "start_time": rule.start_time,
            "end_time": rule.end_time,
            "price": rule.price,
        }
        changed = {**current, **data.model_dump(exclude_unset=True)}
        candidate = PriceRule(id=rule.id, court_id=rule.court_id, **changed)
        start, end = minute_range(candidate.start_time, candidate.end_time)
        if start >= end:
            raise BusinessRuleError("start_time must be before end_time")
        await self._check_no_overlap(candidate)

        for field, value in changed.items():
            setattr(rule, field, value)
        await self.session.commit()
        # database theke abar porchi, jate 2200 na hoye 2200.00 ferot jay
        await self.session.refresh(rule)
        return rule

    async def delete_rule(self, rule_id: int) -> None:
        rule = await self._get_rule(rule_id)
        await self.courts.delete_price_rule(rule)
        await self.session.commit()

    async def _get_rule(self, rule_id: int) -> PriceRule:
        rule = await self.courts.get_price_rule(rule_id)
        if rule is None:
            raise NotFoundError("Price rule not found")
        return rule

    async def _lock_court(self, court_id: int) -> None:
        if await self.courts.get_for_update(court_id) is None:
            raise NotFoundError("Court not found")

    async def _check_no_overlap(self, rule: PriceRule) -> None:
        for other in await self.courts.list_price_rules(rule.court_id):
            if other.id != rule.id and rules_overlap(rule, other):
                raise ConflictError("This time range overlaps another price rule of the court")
