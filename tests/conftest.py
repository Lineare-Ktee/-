import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROOT_STR = str(ROOT)
TEST_DB_PATH = ROOT / "test_gymai.db"

if ROOT_STR not in sys.path:
    sys.path.insert(0, ROOT_STR)

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["LLM_PROVIDER"] = "mock"
os.environ.pop("OPENAI_API_KEY", None)
os.environ.pop("DEEPSEEK_API_KEY", None)

if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()
