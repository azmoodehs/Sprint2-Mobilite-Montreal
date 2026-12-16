"""AI-assisted: copy staged bronze objects from a read-only GCS bucket to job disk."""
from pathlib import PurePosixPath
from . import config

def pull_bronze(season=None):
    from google.cloud import storage
    client = storage.Client()
    for blob in client.list_blobs(config.GCS_BUCKET, prefix="bronze/"):
        parts = PurePosixPath(blob.name).parts
        if len(parts) < 3 or parts[1] not in ("bixi", "weather") or ".." in parts or blob.name.endswith("/"):
            continue
        if season and str(season) not in blob.name:
            continue
        target = config.BRONZE.joinpath(*parts[1:])
        target.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(target))
