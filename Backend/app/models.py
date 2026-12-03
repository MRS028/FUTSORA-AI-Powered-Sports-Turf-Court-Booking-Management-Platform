"""Imports every model once, so SQLAlchemy and Alembic know about all tables."""

from app.core.database import Base
from app.modules.app_settings import models as app_settings
from app.modules.bookings import models as bookings
from app.modules.chat import models as chat
from app.modules.courts import models as courts
from app.modules.knowledge import models as knowledge
from app.modules.memberships import models as memberships
from app.modules.notifications import models as notifications
from app.modules.payments import models as payments
from app.modules.pricing import models as pricing
from app.modules.users import models as users
from app.modules.venues import models as venues

__all__ = [
    "Base",
    "app_settings",
    "bookings",
    "chat",
    "courts",
    "knowledge",
    "memberships",
    "notifications",
    "payments",
    "pricing",
    "users",
    "venues",
]
