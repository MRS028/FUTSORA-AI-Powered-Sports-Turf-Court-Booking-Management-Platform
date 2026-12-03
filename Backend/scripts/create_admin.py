"""Create the first admin, or promote an existing user to admin.

Run from the repository root:
    uv run --directory Backend python -m scripts.create_admin --email you@example.com
"""

import argparse
import asyncio
import getpass
import sys
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import close_database, get_session_factory
from app.core.exceptions import AppError, ConflictError
from app.models import Base  # noqa: F401  (loads all models before the first query)
from app.modules.auth.schemas.auth import RegisterRequest
from app.modules.auth.services.auth_service import AuthService
from app.modules.users.models import User, UserRole
from app.modules.users.repositories.user_repository import UserRepository


async def promote_to_admin(session: AsyncSession, email: str) -> User | None:
    user = await UserRepository(session).get_by_email(email.strip().lower())
    if user is None:
        return None
    user.role = UserRole.ADMIN
    user.is_active = True
    user.email_verified_at = user.email_verified_at or datetime.now(UTC)  # the operator vouches
    await session.commit()
    return user


async def create_admin(session: AsyncSession, data: RegisterRequest) -> User:
    # same rules as registration (validation, hashing, duplicate check)
    user = await AuthService(session).register(data)
    user.role = UserRole.ADMIN
    user.email_verified_at = datetime.now(UTC)  # made on the server by the operator
    await session.commit()
    return user


async def run(args: argparse.Namespace) -> int:
    async with get_session_factory()() as session:
        if args.promote:
            user = await promote_to_admin(session, args.email)
            if user is None:
                print("No user found with this email.")
                return 1
        else:
            # password command line e nei na, karon shell history te theke jay
            password = getpass.getpass("Password (at least 8 characters): ")
            if password != getpass.getpass("Repeat password: "):
                print("Passwords do not match.")
                return 1
            data = RegisterRequest(
                name=args.name, email=args.email, phone=args.phone, password=password
            )
            user = await create_admin(session, data)

    print(f"{user.email} is now an admin.")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create or promote an admin user.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", help="required for a new admin")
    parser.add_argument("--phone", help="required for a new admin")
    parser.add_argument("--promote", action="store_true", help="promote an existing user")
    args = parser.parse_args()
    if not args.promote and not (args.name and args.phone):
        parser.error("--name and --phone are required to create a new admin")
    return args


async def main() -> int:
    args = parse_args()
    try:
        return await run(args)
    except ValidationError as error:
        for item in error.errors():
            print(f"{item['loc'][-1]}: {item['msg']}")
    except ConflictError as error:
        print(f"{error.message}. Use --promote to make that user an admin.")
    except AppError as error:
        print(error.message)
    finally:
        await close_database()
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
