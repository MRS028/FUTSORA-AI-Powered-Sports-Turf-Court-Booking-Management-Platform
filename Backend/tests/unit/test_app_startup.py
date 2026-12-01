import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


def test_app_alone_loads_every_database_model():
    # A new process: inside pytest other imports already load all models and hide the problem.
    code = "import app.main; from sqlalchemy.orm import configure_mappers; configure_mappers()"

    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
