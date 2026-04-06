"""S3 content sync for persisting generated content across container restarts."""

import logging
import os

import boto3

from src.config import PROJECT_DIR

logger = logging.getLogger(__name__)

BUCKET = os.environ.get("CONTENT_S3_BUCKET")


def sync_content_to_s3():
    """Upload new/modified files in content/ to S3.

    Called after each orchestrator workflow completes. Skips silently
    if CONTENT_S3_BUCKET is not set (local development).
    """
    if not BUCKET:
        logger.debug("CONTENT_S3_BUCKET not set, skipping S3 sync")
        return

    content_dir = PROJECT_DIR / "content"
    if not content_dir.exists():
        return

    s3 = boto3.client("s3")
    for path in content_dir.rglob("*"):
        if path.is_file():
            key = f"content/{path.relative_to(content_dir)}"
            s3.upload_file(str(path), BUCKET, key)
            logger.info("Synced %s to s3://%s/%s", path.name, BUCKET, key)
