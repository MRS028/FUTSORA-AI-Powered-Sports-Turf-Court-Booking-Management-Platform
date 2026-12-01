from typing import Annotated

from fastapi import Depends

from app.core.dependencies import DbSession
from app.modules.courts.services.court_service import CourtService
from app.modules.courts.services.price_rule_service import PriceRuleService


def get_court_service(session: DbSession) -> CourtService:
    return CourtService(session)


def get_price_rule_service(session: DbSession) -> PriceRuleService:
    return PriceRuleService(session)


CourtServiceDep = Annotated[CourtService, Depends(get_court_service)]
PriceRuleServiceDep = Annotated[PriceRuleService, Depends(get_price_rule_service)]
