"""Settings, read from the environment (.env at the repo root)."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

PROJECT_ID = os.environ.get("PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT", "")  # set in .env
REGION = os.environ.get("REGION", "asia-south1")
BUCKET = os.environ.get("BUCKET", f"agent-factory-{PROJECT_ID}")
DESIGNER_MODEL = os.environ.get("DESIGNER_MODEL", "gemini-3.1-pro-preview")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "gemini-3.5-flash")
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "gemini-3.5-flash")
CASE_THRESHOLD = float(os.environ.get("CASE_THRESHOLD", "0.6"))  # judge score a test case needs to pass
PASS_RATE = float(os.environ.get("PASS_RATE", "0.8"))  # share of test cases that must pass to ship
FIX_LOOP = os.environ.get("FIX_LOOP", "0") == "1"
LABELS = "app=agent-factory,purpose=talk-demo"

AGENTS_DIR = ROOT / "agents"
TOOL_LIBRARY_DIR = ROOT / "tool_library"
TEMPLATES_DIR = ROOT / "templates"

# Gemini on Vertex AI (also used by ADK inside the factory and the generated agents)
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", PROJECT_ID)
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")


def agent_service_account(name: str) -> str:
    """One least-privilege service account per generated agent (created by infra/agent_sa.sh)."""
    short = ("af-" + name.replace("_", "-"))[:30].rstrip("-")
    return f"{short}@{PROJECT_ID}.iam.gserviceaccount.com"
