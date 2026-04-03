import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1].parent
BACKEND_ROOT = REPO_ROOT / "backend"
FRONTEND_ROOT = REPO_ROOT / "frontend"
BACKEND_TESTS_ROOT = BACKEND_ROOT / "tests"
BACKEND_DBT_ROOT = BACKEND_ROOT / "gedw_dbt"
BACKEND_DOCS_ROOT = BACKEND_ROOT / "docs"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
