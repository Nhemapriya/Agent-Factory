"""Upload the knowledge documents to gs://<bucket>/knowledge/ (safe to re-run)."""

import sys
from pathlib import Path

from google.cloud import storage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from factory import config  # noqa: E402

client = storage.Client(project=config.PROJECT_ID)
bucket = client.lookup_bucket(config.BUCKET)
if bucket is None:
    bucket = client.bucket(config.BUCKET)
    bucket.labels = dict(kv.split("=") for kv in config.LABELS.split(","))
    bucket.iam_configuration.uniform_bucket_level_access_enabled = True
    bucket = client.create_bucket(bucket, location=config.REGION)
    print("created bucket", bucket.name)
base = config.ROOT / "knowledge"
for p in sorted(base.rglob("*.md")):
    name = "knowledge/" + str(p.relative_to(base))
    bucket.blob(name).upload_from_filename(p, content_type="text/markdown")
    print("uploaded", f"gs://{config.BUCKET}/{name}")
