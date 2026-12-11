"""search_docs: keyword search over a knowledge collection stored in Cloud Storage."""

import os
import re
from functools import lru_cache
from pathlib import Path

BUCKET = os.environ.get("KNOWLEDGE_BUCKET", "")
PREFIX = os.environ.get("KNOWLEDGE_PREFIX", "")  # e.g. knowledge/finance/
LOCAL_DIR = os.environ.get("KNOWLEDGE_LOCAL_DIR", "")  # offline fallback for rehearsals

_WORD = re.compile(r"[a-z0-9₹]+")
_STOP = set("a an the is are was of to in on for and or with can i my we our do does how what when who be it this that by at as from".split())


def configure(bucket: str, prefix: str) -> None:
    """Set the default bucket/prefix (the generated agent calls this with values from its spec)."""
    global BUCKET, PREFIX
    BUCKET = os.environ.get("KNOWLEDGE_BUCKET", bucket)
    PREFIX = os.environ.get("KNOWLEDGE_PREFIX", prefix)
    _load.cache_clear()


@lru_cache(maxsize=1)
def _load() -> tuple:
    docs = {}
    if LOCAL_DIR:
        base = Path(LOCAL_DIR) / PREFIX.removeprefix("knowledge/")
        for p in sorted(base.rglob("*.md")):
            docs[str(p.relative_to(base))] = p.read_text()
    else:
        from google.cloud import storage
        client = storage.Client()
        for blob in client.list_blobs(BUCKET, prefix=PREFIX):
            if blob.name.endswith(".md"):
                docs[blob.name.removeprefix(PREFIX)] = blob.download_as_text()
    sections = []
    for name, text in docs.items():
        heading, buf = "", []
        for line in text.splitlines():
            if line.startswith("#"):
                if "".join(buf).strip():
                    sections.append((name, heading, "\n".join(buf).strip()))
                heading, buf = line.lstrip("# ").strip(), []
            else:
                buf.append(line)
        if "".join(buf).strip():
            sections.append((name, heading, "\n".join(buf).strip()))
    return tuple(sections)


def _terms(s: str) -> set:
    return {w for w in _WORD.findall(s.lower()) if w not in _STOP}


def search_docs(query: str) -> dict:
    """Search this agent's knowledge documents and return the most relevant sections.

    Use it for any question about company policy, runbooks, owning teams or procedures.
    Cite the returned `source` and `section` in your answer.

    Args:
        query: What to look for, in a few keywords (e.g. "hotel limit metro city").

    Returns:
        A dict with `results`: up to 3 sections, each with source, section and text.
    """
    q = _terms(query)
    scored = []
    for name, heading, body in _load():
        words = _terms(heading + " " + body + " " + name.replace("-", " "))
        head = _terms(heading + " " + name.replace("-", " "))
        score = len(q & words) + 2 * len(q & head)
        if score:
            scored.append((score, name, heading, body))
    scored.sort(key=lambda r: -r[0])
    return {"results": [{"source": n, "section": h, "text": b[:1500]} for _, n, h, b in scored[:3]]}
