"""Handlers for file uploads and thread messages in Slack.

This is the core orchestration module. It:
1. Listens for file_shared events (PDF uploads)
2. Tracks conversation state per thread
3. Routes to Reducto (parse) -> Claude (analyze) -> Slack (respond)
"""

import json
import logging
import threading

from slack_bolt import App

from services import reducto_service, llm_service
from utils.slack_helpers import (
    download_slack_file,
    get_file_info,
    is_pdf,
    send_threaded_message,
    send_thinking_message,
    update_message,
    format_analysis_response,
    format_doc_check_response,
)

logger = logging.getLogger(__name__)

# In-memory conversation state. Keyed by "channel_id:thread_ts"
# This is fine for MVP. For production, use Redis or a database.
_conversations: dict[str, dict] = {}
_lock = threading.Lock()


def _conv_key(channel: str, thread_ts: str) -> str:
    return f"{channel}:{thread_ts}"


def _get_conv(channel: str, thread_ts: str) -> dict | None:
    with _lock:
        return _conversations.get(_conv_key(channel, thread_ts))


def _set_conv(channel: str, thread_ts: str, data: dict):
    with _lock:
        _conversations[_conv_key(channel, thread_ts)] = data


def register(app: App):
    """Register all file and message handlers on the Slack app."""

    @app.event("file_shared")
    def handle_file_shared(event, client, say):
        """Triggered when a user shares a file in a channel the bot is in."""
        file_id = event.get("file_id")
        channel_id = event.get("channel_id")
        user_id = event.get("user_id")

        if not file_id or not channel_id:
            return

        # Get file info
        try:
            file_info = get_file_info(client, file_id)
        except Exception as e:
            logger.error("Failed to get file info for %s: %s", file_id, e)
            return

        if not is_pdf(file_info):
            return  # Silently ignore non-PDF files

        # Determine thread context
        # file_shared events don't always have thread_ts, so we check the
        # message that shared the file.
        # Use the file's shares to find the thread, or start a new thread.
        thread_ts = None
        shares = file_info.get("shares", {})
        for share_type in ("public", "private"):
            channel_shares = shares.get(share_type, {}).get(channel_id, [])
            if channel_shares:
                thread_ts = channel_shares[0].get("thread_ts") or channel_shares[0].get("ts")
                break

        if not thread_ts:
            # No thread context found. This can happen; post to channel as new thread.
            result = client.chat_postMessage(
                channel=channel_id,
                text=":page_facing_up: PDF detected. Analyzing...",
            )
            thread_ts = result["ts"]
        else:
            pass  # We have a thread to reply in

        # Check if this is an existing RFE thread or a new one
        conv = _get_conv(channel_id, thread_ts)

        if conv is None:
            # New RFE upload — start analysis pipeline
            _handle_new_rfe(client, channel_id, thread_ts, file_info)
        else:
            # Existing thread — this is a supporting document
            _handle_supporting_doc(client, channel_id, thread_ts, file_info, conv)

    @app.event("message")
    def handle_message(event, client, say):
        """Handle text messages in threads — specifically the 'draft' command."""
        # Ignore bot messages
        if event.get("bot_id") or event.get("subtype"):
            return

        thread_ts = event.get("thread_ts")
        channel = event.get("channel")
        text = (event.get("text") or "").strip().lower()

        if not thread_ts or not channel:
            return

        conv = _get_conv(channel, thread_ts)
        if not conv:
            return  # Not an RFE thread we're tracking

        if text == "draft":
            _handle_draft_request(client, channel, thread_ts, conv)


def _handle_new_rfe(client, channel: str, thread_ts: str, file_info: dict):
    """Process a new RFE PDF upload: parse, analyze, respond."""
    thinking_ts = send_thinking_message(client, channel, thread_ts)

    try:
        # Step 1: Download from Slack
        file_bytes, filename = download_slack_file(client, file_info)
        update_message(
            client, channel, thinking_ts,
            ":hourglass_flowing_sand: Downloaded. Parsing PDF with Reducto..."
        )

        # Step 2: Parse with Reducto
        rfe_text = reducto_service.parse_pdf(file_bytes, filename)
        update_message(
            client, channel, thinking_ts,
            ":hourglass_flowing_sand: Parsed. Analyzing RFE with AI..."
        )

        # Step 3: Analyze with Claude
        analysis = llm_service.analyze_rfe(rfe_text)

        # Step 4: Save conversation state
        # Collect all document names from all deficiencies
        all_needed = []
        for d in analysis.get("deficiencies", []):
            for doc in d.get("documents_needed", []):
                all_needed.append(doc["document"])

        _set_conv(channel, thread_ts, {
            "stage": "awaiting_docs",
            "rfe_text": rfe_text,
            "rfe_analysis": analysis,
            "needed_docs": all_needed,
            "uploaded_docs": {},
            "thread_ts": thread_ts,
        })

        # Step 5: Format and send response
        response_text = format_analysis_response(analysis)
        update_message(client, channel, thinking_ts, response_text)

    except Exception as e:
        logger.exception("Error processing RFE: %s", e)
        update_message(
            client, channel, thinking_ts,
            f":x: Error processing RFE: {str(e)}"
        )


def _handle_supporting_doc(
    client, channel: str, thread_ts: str, file_info: dict, conv: dict
):
    """Process a supporting document upload in an existing RFE thread."""
    thinking_ts = send_thinking_message(client, channel, thread_ts)

    try:
        # Download and parse
        file_bytes, filename = download_slack_file(client, file_info)
        update_message(
            client, channel, thinking_ts,
            f":hourglass_flowing_sand: Parsing _{filename}_..."
        )

        parsed_text = reducto_service.parse_pdf(file_bytes, filename)

        # Add to uploaded docs
        conv["uploaded_docs"][filename] = parsed_text

        update_message(
            client, channel, thinking_ts,
            f":hourglass_flowing_sand: Checking document completeness..."
        )

        # Check what we have vs what we need
        doc_check = llm_service.check_documents(
            conv["rfe_analysis"], conv["uploaded_docs"]
        )

        # Update state
        if doc_check.get("ready_to_draft"):
            conv["stage"] = "ready_to_draft"
        _set_conv(channel, thread_ts, conv)

        # Respond
        response_text = format_doc_check_response(doc_check)
        update_message(client, channel, thinking_ts, response_text)

    except Exception as e:
        logger.exception("Error processing supporting doc: %s", e)
        update_message(
            client, channel, thinking_ts,
            f":x: Error processing document: {str(e)}"
        )


def _handle_draft_request(client, channel: str, thread_ts: str, conv: dict):
    """Generate the RFE response letter when user types 'draft'."""
    if not conv.get("uploaded_docs"):
        send_threaded_message(
            client, channel, thread_ts,
            ":warning: No supporting documents uploaded yet. Upload documents first, then type `draft`."
        )
        return

    thinking_ts = send_thinking_message(client, channel, thread_ts)

    try:
        update_message(
            client, channel, thinking_ts,
            ":hourglass_flowing_sand: Drafting RFE response letter... This may take a moment."
        )

        letter = llm_service.draft_response(
            conv["rfe_text"],
            conv["rfe_analysis"],
            conv["uploaded_docs"],
        )

        conv["stage"] = "drafted"
        _set_conv(channel, thread_ts, conv)

        # Remove the thinking message
        update_message(
            client, channel, thinking_ts,
            ":white_check_mark: Response letter drafted!"
        )

        # Send the letter (may be long, so slack_helpers handles that)
        send_threaded_message(client, channel, thread_ts, letter)

    except Exception as e:
        logger.exception("Error drafting response: %s", e)
        update_message(
            client, channel, thinking_ts,
            f":x: Error drafting response: {str(e)}"
        )
