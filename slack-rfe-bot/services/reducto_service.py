"""Reducto API service for parsing PDFs into structured text."""

import logging
import os
import tempfile
from pathlib import Path

import requests
from reducto import Reducto

logger = logging.getLogger(__name__)

_client: Reducto | None = None


def _get_client() -> Reducto:
    """Lazy-init Reducto client."""
    global _client
    if _client is None:
        api_key = os.environ.get("REDUCTO_API_KEY")
        if not api_key:
            raise RuntimeError("REDUCTO_API_KEY environment variable not set")
        _client = Reducto(api_key=api_key)
    return _client


def parse_pdf(file_bytes: bytes, filename: str = "document.pdf") -> str:
    """Parse a PDF using Reducto and return combined text content.

    Args:
        file_bytes: Raw PDF bytes downloaded from Slack.
        filename: Original filename for reference.

    Returns:
        Combined text from all parsed chunks.
    """
    client = _get_client()

    # Write bytes to temp file for upload
    suffix = Path(filename).suffix or ".pdf"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = Path(tmp.name)

    try:
        # Upload to Reducto
        logger.info("Uploading %s to Reducto (%d bytes)", filename, len(file_bytes))
        upload_result = client.upload(file=tmp_path)

        # Parse the uploaded file using the `input` parameter
        logger.info("Parsing %s with Reducto (file_id: %s)", filename, upload_result.file_id)
        parse_response = client.parse.run(
            input=f"reducto://{upload_result.file_id}",
        )

        # Extract text from chunks.
        # Response.result is either ResultFullResult (has .chunks) or
        # ResultURLResult (has .url to fetch full result from).
        result = parse_response.result
        chunks = []

        if hasattr(result, "chunks"):
            # Full result returned inline
            for chunk in result.chunks:
                if chunk.content:
                    chunks.append(chunk.content)
        elif hasattr(result, "url"):
            # Result too large — fetch from presigned URL
            logger.info("Result returned as URL, fetching: %s", result.url)
            resp = requests.get(result.url, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            for chunk in data.get("chunks", []):
                content = chunk.get("content", "")
                if content:
                    chunks.append(content)

        combined = "\n\n".join(chunks)

        if not combined.strip():
            logger.warning("Reducto returned empty content for %s", filename)
            return "[Document could not be parsed — no text content extracted]"

        logger.info("Parsed %s: %d chunks, %d chars", filename, len(chunks), len(combined))
        return combined

    finally:
        # Clean up temp file
        try:
            tmp_path.unlink()
        except OSError:
            pass
