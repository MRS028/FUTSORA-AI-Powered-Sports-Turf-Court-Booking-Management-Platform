"""Reads and changes the settings in definitions.py. Values are stored as text."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.modules.app_settings.definitions import BY_KEY, DEFINITIONS, SettingDef
from app.modules.app_settings.models import AppSetting


def parse(definition: SettingDef, text: str) -> Any:
    if definition.kind == "bool":
        return text == "true"
    if definition.kind == "int":
        return int(text)
    if definition.kind == "float":
        return float(text)
    return text


def check(definition: SettingDef, value: Any) -> Any:
    """The value an admin sent, or an error that says what is wrong."""
    label = definition.label
    if definition.kind == "bool":
        if not isinstance(value, bool):
            raise BusinessRuleError(f"{label}: send true or false")
        return value
    if definition.kind in ("int", "float"):
        is_number = isinstance(value, int | float) and not isinstance(value, bool)
        if not is_number or (definition.kind == "int" and not isinstance(value, int)):
            raise BusinessRuleError(f"{label}: send a number")
        low, high = definition.minimum, definition.maximum
        if (low is not None and value < low) or (high is not None and value > high):
            raise BusinessRuleError(f"{label}: must be between {low} and {high}")
        return value
    if not isinstance(value, str):
        raise BusinessRuleError(f"{label}: send text")
    value = value.strip()
    if len(value) > definition.max_length:
        raise BusinessRuleError(f"{label}: at most {definition.max_length} characters")
    return value


def store(value: Any) -> str:
    return ("true" if value else "false") if isinstance(value, bool) else str(value)


class RuntimeSettings:
    """The effective values: what an admin saved, otherwise the default."""

    def __init__(self, saved: dict[str, str]) -> None:
        self.saved = saved

    @classmethod
    async def load(cls, session: AsyncSession) -> "RuntimeSettings":
        rows = await session.execute(select(AppSetting.key, AppSetting.value))
        return cls({key: value for key, value in rows.all() if key in BY_KEY})

    def get(self, key: str) -> Any:
        definition = BY_KEY[key]
        if key in self.saved:
            return parse(definition, self.saved[key])
        return definition.default()


class SettingsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_settings(self) -> list[dict[str, Any]]:
        runtime = await RuntimeSettings.load(self.session)
        return [
            {
                "key": item.key,
                "group": item.group,
                "label": item.label,
                "description": item.description,
                "kind": item.kind,
                "value": runtime.get(item.key),
                "default": item.default(),
                "is_default": item.key not in runtime.saved,
                "minimum": item.minimum,
                "maximum": item.maximum,
                "max_length": item.max_length if item.kind == "text" else None,
            }
            for item in DEFINITIONS
        ]

    async def update(self, admin_id: int, changes: dict[str, Any]) -> list[dict[str, Any]]:
        # check everything first, so a bad value changes nothing
        clean: dict[str, Any] = {}
        for key, value in changes.items():
            definition = BY_KEY.get(key)
            if definition is None:
                raise NotFoundError(f"Unknown setting: {key[:60]}")
            clean[key] = None if value is None else check(definition, value)

        for key, value in clean.items():
            row = await self.session.get(AppSetting, key)
            if value is None:  # null puts the default back
                if row is not None:
                    await self.session.delete(row)
            elif row is None:
                self.session.add(AppSetting(key=key, value=store(value), updated_by=admin_id))
            else:
                row.value = store(value)
                row.updated_by = admin_id
        await self.session.commit()
        return await self.list_settings()
