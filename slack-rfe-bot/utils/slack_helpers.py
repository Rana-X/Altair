"""Utilities for downloading files from Slack and sending threaded messages."""

import io
import logging
import requests

from slack_sdk import WebClient

logger = logging.getLogger(__name__)


def download_slack_file(client: WebClient, file_info: dict) -> tuple[bytes, str]:
    """Download a file from Slack using bot token.

    Args:
        client: Slack WebClient instance (has the bot token).
        file_info: File object from Slack event (must have url_private and name).

    Returns:
        Tuple of (file_bytes, filename).
    """
    url = file_info["url_private"]
    filename = file_info.get("name", "document.pdf")
    token = client.token

    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        timeout=60,
    )
    resp.raise_for_status()

    logger.info("Downloaded %s (%d bytes)", filename, len(resp.content))
    return resp.content, filename


def send_threaded_message(client: WebClient, channel: str, thread_ts: str, text: str):
    """Send a message in a Slack thread.

    For long messages (>3000 chars), sends as a text snippet file instead.
    """
    if len(text) <= 3000:
        client.chat_postMessage(
            channel=channel,
            thread_ts=thread_ts,
            text=text,
        )
    else:
        # Long content: upload as a text snippet so Slack doesn't truncate
        client.files_upload_v2(
            channel=channel,
            thread_ts=thread_ts,
            content=text,
            filename="rfe_response.md",
            title="RFE Response Letter",
            initial_comment="Here is the drafted RFE response letter:",
        )


def send_thinking_message(client: WebClient, channel: str, thread_ts: str) -> str:
    """Post a 'Processing...' placeholder and return its ts for later update."""
    result = client.chat_postMessage(
        channel=channel,
        thread_ts=thread_ts,
        text=":hourglass_flowing_sand: Processing your document...",
    )
    return result["ts"]


def update_message(client: WebClient, channel: str, ts: str, text: str):
    """Update an existing message by ts."""
    client.chat_update(
        channel=channel,
        ts=ts,
        text=text,
    )


def get_file_info(client: WebClient, file_id: str) -> dict:
    """Retrieve full file info from Slack API."""
    result = client.files_info(file=file_id)
    return result["file"]


def is_pdf(file_info: dict) -> bool:
    """Check if the Slack file is a PDF."""
    mimetype = file_info.get("mimetype", "")
    name = file_info.get("name", "")
    return mimetype == "application/pdf" or name.lower().endswith(".pdf")


def format_doc_list(documents: list[dict]) -> str:
    """Format a list of needed documents for display in Slack."""
    lines = []
    for i, doc in enumerate(documents, 1):
        priority_emoji = {
            "critical": ":red_circle:",
            "important": ":large_orange_circle:",
            "supporting": ":white_circle:",
        }.get(doc.get("priority", ""), ":white_circle:")

        source = doc.get("source", "unknown")
        lines.append(
            f"{priority_emoji} *{i}. {doc['document']}*\n"
            f"    Source: _{source}_ | {doc.get('description', '')}"
        )
    return "\n".join(lines)


def format_analysis_response(analysis: dict) -> str:
    """Format the RFE analysis into a readable Slack message."""
    parts = []

    petition = analysis.get("petition_type", "Unknown")
    receipt = analysis.get("receipt_number")
    deadline = analysis.get("response_deadline")

    header = f":page_facing_up: *RFE Analysis Complete*\n"
    header += f"*Petition Type:* {petition}\n"
    if receipt:
        header += f"*Receipt #:* {receipt}\n"
    if deadline:
        header += f":warning: *Response Deadline:* {deadline}\n"
    parts.append(header)

    deficiencies = analysis.get("deficiencies", [])
    parts.append(f"\n:mag: *{len(deficiencies)} Deficiencies Identified:*\n")

    all_docs = []
    for i, d in enumerate(deficiencies, 1):
        parts.append(f"*{i}. {d['reason']}*")
        parts.append(f"   USCIS Concern: _{d.get('uscis_concern', 'N/A')}_\n")

        for doc in d.get("documents_needed", []):
            all_docs.append(doc)

    parts.append("\n:clipboard: *Documents to Collect:*\n")
    parts.append(format_doc_list(all_docs))

    parts.append(
        "\n\n:arrow_up: *Upload each document as a PDF in this thread.* "
        "I'll track what's been received and let you know when we're ready to draft the response."
    )

    if analysis.get("general_notes"):
        parts.append(f"\n:bulb: *Strategy Notes:* {analysis['general_notes']}")

    return "\n".join(parts)


def format_doc_check_response(check: dict) -> str:
    """Format document check results for Slack."""
    parts = []

    if check.get("status") == "complete":
        parts.append(":white_check_mark: *All documents received!*\n")
    else:
        parts.append(":clipboard: *Document Collection Update:*\n")

    received = check.get("documents_received", [])
    if received:
        parts.append("*Received:*")
        for doc in received:
            emoji = ":white_check_mark:" if doc.get("assessment") == "adequate" else ":warning:"
            parts.append(f"  {emoji} {doc['document_name']}")
            if doc.get("notes"):
                parts.append(f"      _{doc['notes']}_")
        parts.append("")

    still_needed = check.get("still_needed", [])
    if still_needed:
        parts.append("*Still Needed:*")
        for doc in still_needed:
            parts.append(f"  :red_circle: *{doc['document']}* (from _{doc['source']}_)")
        parts.append(
            "\n:arrow_up: Upload remaining documents in this thread."
        )

    if check.get("ready_to_draft"):
        parts.append(
            "\n:rocket: *Ready to draft the response letter!* "
            "Type `draft` in this thread to generate it."
        )

    return "\n".join(parts)
