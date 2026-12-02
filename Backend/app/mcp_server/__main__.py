"""Run the MCP server over stdio, for clients that start it as a program.

    uv run --directory Backend python -m app.mcp_server

stdout carries the protocol, so logs go to stderr (the default of the logging handler).
"""

from app import models  # noqa: F401  (relationship gulor jonno sob model load hote hobe)
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.mcp_server.server import build_mcp_server


def main() -> None:
    setup_logging(get_settings().log_level)
    build_mcp_server().run("stdio")


if __name__ == "__main__":
    main()
