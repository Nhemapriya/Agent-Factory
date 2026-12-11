"""Artifacts and the agent registry, both in Cloud Storage.

gs://<bucket>/specs/<agent>/v<N>/spec.json     the design (plus the original request)
gs://<bucket>/evals/<agent>/v<N>/report.json   the design review + eval results (pass OR fail)
gs://<bucket>/registry.json                    every agent the factory has built, with its status
"""

import json
import re
from datetime import datetime, timedelta, timezone

from google.cloud import storage

from . import config

IST = timezone(timedelta(hours=5, minutes=30))
_client = None


def _bucket():
    global _client
    if _client is None:
        _client = storage.Client(project=config.PROJECT_ID)
    return _client.bucket(config.BUCKET)


def gs(path: str) -> str:
    return f"gs://{config.BUCKET}/{path}"


def next_version(name: str) -> int:
    versions = [int(m.group(1)) for b in _bucket().client.list_blobs(config.BUCKET, prefix=f"specs/{name}/")
                if (m := re.match(rf"specs/{re.escape(name)}/v(\d+)/", b.name))]
    return max(versions, default=0) + 1


def _put(path: str, data) -> str:
    text = data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False)
    _bucket().blob(path).upload_from_string(text, content_type="text/markdown" if path.endswith(".md")
                                            else "application/json")
    return gs(path)


def save_artifacts(name: str, version: int, spec: dict, request: str, report: dict) -> dict:
    return {"spec_uri": _put(f"specs/{name}/v{version}/spec.json", spec),
            "request_uri": _put(f"specs/{name}/v{version}/request.md", request),
            "report_uri": _put(f"evals/{name}/v{version}/report.json", report)}


def load_registry() -> list[dict]:
    blob = _bucket().blob("registry.json")
    return json.loads(blob.download_as_text()) if blob.exists() else []


def register(entry: dict) -> list[dict]:
    """Upsert one agent version into the registry."""
    reg = [e for e in load_registry() if not (e["name"] == entry["name"] and e["version"] == entry["version"])]
    entry = {**entry, "updated": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")}
    reg.append(entry)
    reg.sort(key=lambda e: (e["name"], e["version"]))
    _put("registry.json", reg)
    return reg


def get_entry(name: str, version: int | None = None) -> dict | None:
    rows = [e for e in load_registry() if e["name"] == name and (version is None or e["version"] == version)]
    return max(rows, key=lambda e: e["version"]) if rows else None


def print_registry() -> None:
    rows = load_registry()
    if not rows:
        print("Registry is empty.")
        return
    print(f"{'agent':28} {'ver':>3}  {'status':10} {'eval':>6}  url / reason")
    for e in rows:
        ev = f"{e['passed_cases']}/{e['total_cases']}" if e.get("total_cases") else "-"
        tail = e.get("url") or "; ".join(e.get("reasons", []))[:70]
        print(f"{e['name']:28} v{e['version']:<2}  {e['status']:10} {ev:>6}  {tail}")


if __name__ == "__main__":
    print_registry()
