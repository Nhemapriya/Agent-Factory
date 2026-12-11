"""Step 4: ship. Deploy a generated agent to Cloud Run, but only if its eval gate passed.

`adk deploy cloud_run` packages the agent folder, Cloud Build builds the container (stored in
Artifact Registry) and Cloud Run serves it with the ADK web UI. Each agent runs as its own
least-privilege service account. Deploys take a few minutes, so they run in the background.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import config

LOGS = config.ROOT / ".factory" / "logs"
GCLOUD = shutil.which("gcloud") or "/opt/homebrew/bin/gcloud"


def service_name(name: str) -> str:
    return name.replace("_", "-")


def _gc(*args, check=False):
    return subprocess.run([GCLOUD, *args, f"--project={config.PROJECT_ID}", "--quiet"],
                          capture_output=True, text=True, check=check)


def gcloud_ready() -> str | None:
    """None if gcloud can talk to the project, else the reason."""
    r = _gc("projects", "describe", config.PROJECT_ID, "--format=value(projectId)")
    return None if r.returncode == 0 else (r.stderr.strip().splitlines() or ["gcloud failed"])[0]


def ensure_service_account(name: str) -> str:
    """Create the agent's own SA: it may read its knowledge in the bucket and call Gemini, nothing else."""
    sa = config.agent_service_account(name)
    if _gc("iam", "service-accounts", "describe", sa).returncode != 0:
        _gc("iam", "service-accounts", "create", sa.split("@")[0],
            f"--display-name=Agent Factory: {name}", check=True)
    _gc("projects", "add-iam-policy-binding", config.PROJECT_ID, f"--member=serviceAccount:{sa}",
        "--role=roles/aiplatform.user", "--condition=None", check=True)
    _gc("storage", "buckets", "add-iam-policy-binding", f"gs://{config.BUCKET}",
        f"--member=serviceAccount:{sa}", "--role=roles/storage.objectViewer", check=True)
    return sa


def start_deploy(name: str) -> dict:
    LOGS.mkdir(parents=True, exist_ok=True)
    sa = ensure_service_account(name)
    adk = str(Path(sys.executable).parent / "adk")
    cmd = [adk, "deploy", "cloud_run", f"--project={config.PROJECT_ID}", f"--region={config.REGION}",
           f"--service_name={service_name(name)}", "--with_ui", "--python_version=3.12",
           "--env=GOOGLE_GENAI_USE_VERTEXAI=TRUE", "--env=GOOGLE_CLOUD_LOCATION=global",
           f"--env=GOOGLE_CLOUD_PROJECT={config.PROJECT_ID}", f"--env=AGENT_MODEL={config.AGENT_MODEL}",
           str(config.AGENTS_DIR / name), "--",
           f"--service-account={sa}", f"--labels={config.LABELS},agent={service_name(name)}",
           "--no-allow-unauthenticated", "--max-instances=2", "--memory=1Gi", "--quiet"]
    log = open(LOGS / f"{name}-deploy.log", "w")
    log.write("$ " + " ".join(cmd) + "\n\n")
    log.flush()
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=config.ROOT, env=os.environ.copy())
    (LOGS / f"{name}-deploy.pid").write_text(str(proc.pid))
    return {"status": "DEPLOYING", "service": service_name(name), "service_account": sa,
            "log": str((LOGS / f'{name}-deploy.log').relative_to(config.ROOT))}


def deploy_status(name: str) -> dict:
    pid_file = LOGS / f"{name}-deploy.pid"
    running = False
    if pid_file.exists():
        try:
            os.kill(int(pid_file.read_text()), 0)
            running = True
        except (ProcessLookupError, ValueError):
            running = False
    if running:
        return {"status": "DEPLOYING", "hint": "Cloud Build is building the container. Check again in a minute."}
    r = _gc("run", "services", "describe", service_name(name), f"--region={config.REGION}",
            "--format=json(status.url,status.conditions)")
    if r.returncode == 0:
        info = json.loads(r.stdout or "{}")
        url = info.get("status", {}).get("url")
        if url:
            return {"status": "SHIPPED", "url": url,
                    "open_locally": f"gcloud run services proxy {service_name(name)} --region={config.REGION} --port=8090"}
    tail = (LOGS / f"{name}-deploy.log").read_text().splitlines()[-8:] if (LOGS / f"{name}-deploy.log").exists() else []
    return {"status": "DEPLOY_FAILED", "log_tail": tail}
