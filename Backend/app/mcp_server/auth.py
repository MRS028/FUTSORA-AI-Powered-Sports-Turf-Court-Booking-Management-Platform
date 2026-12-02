"""Who is calling an MCP tool.

HTTP: the `Authorization: Bearer <token>` header, the same JWT as the REST API.
stdio: there are no headers, so the token comes from MCP_ACCESS_TOKEN.
No token means an anonymous caller, who can only use the public tools.
"""

from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.modules.bookings.services.booking_service import is_staff
from app.modules.users.models import User
from app.modules.users.repositories.user_repository import UserRepository


def read_token(ctx: Context) -> str | None:
    headers = ctx.headers
    if headers is None:  # stdio
        secret = get_settings().mcp_access_token
        return secret.get_secret_value() if secret else None

    value = headers.get("authorization")
    if not value:
        return None
    scheme, _, token = value.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise ToolError("Invalid Authorization header, use: Bearer <access token>")
    return token.strip()


async def authenticate(ctx: Context, session: AsyncSession) -> User | None:
    token = read_token(ctx)
    if token is None:
        return None
    try:
        user_id = decode_access_token(token)
    except UnauthorizedError as error:
        raise ToolError(error.message) from None

    # role sobsomoy database theke, token theke na
    user = await UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active:
        raise ToolError("This account is not available")
    return user


def require_staff(user: User | None) -> User:
    if user is None:
        raise ToolError("Login required: send an access token of a staff or admin user")
    if not is_staff(user):
        raise ToolError("Only staff and admin can use this tool")
    return user
