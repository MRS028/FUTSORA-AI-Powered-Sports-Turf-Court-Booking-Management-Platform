"""Write the OpenAPI document of the API to a file. The frontend builds its types from it.

Run from the repository root:
    uv run --directory Backend python -m scripts.export_openapi ../Frontend/openapi.json
"""

import json
import sys

from app.main import app


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m scripts.export_openapi OUTPUT.json")
        return 1
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as handle:
        json.dump(app.openapi(), handle, indent=2, ensure_ascii=False)
    print(f"OpenAPI written to {sys.argv[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
