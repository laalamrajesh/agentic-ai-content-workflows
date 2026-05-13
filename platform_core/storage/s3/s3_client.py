"""Async S3 client built on aioboto3.

Sized for handling large workflow inputs/outputs (e.g. parsed PDFs) that
exceed the SQS 256KB message limit. The client lazily creates a session so
importing this module is cheap and works even with no AWS credentials
during tests.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache

import aioboto3

from platform_core.shared.settings import settings


class S3Client:
    """Convenience wrapper around aioboto3's S3 service client."""

    def __init__(self, bucket: str | None = None, region_name: str | None = None) -> None:
        self.bucket = bucket or settings.S3_BUCKET
        self.region_name = region_name or settings.AWS_REGION
        self._session = aioboto3.Session(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=self.region_name,
        )

    @asynccontextmanager
    async def client(self) -> AsyncIterator:
        async with self._session.client("s3") as client:
            yield client

    async def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        if not self.bucket:
            raise RuntimeError("S3_BUCKET is not configured")
        async with self.client() as client:
            await client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)
        return f"s3://{self.bucket}/{key}"

    async def get_bytes(self, key: str) -> bytes:
        if not self.bucket:
            raise RuntimeError("S3_BUCKET is not configured")
        async with self.client() as client:
            response = await client.get_object(Bucket=self.bucket, Key=key)
            async with response["Body"] as stream:
                return await stream.read()

    async def delete(self, key: str) -> None:
        if not self.bucket:
            return
        async with self.client() as client:
            await client.delete_object(Bucket=self.bucket, Key=key)


@lru_cache(maxsize=1)
def get_s3_client() -> S3Client:
    return S3Client()
