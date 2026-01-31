"""LLM service using Anthropic Claude for RFE analysis."""

import json
import logging
import os

import anthropic

from prompts.rfe_analysis import (
    RFE_ANALYSIS_PROMPT,
    DOC_CHECK_PROMPT,
    RESPONSE_DRAFT_PROMPT,
    build_rfe_analysis_messages,
    build_doc_check_messages,
    build_response_draft_messages,
)

logger = logging.getLogger(__name__)

_client: anthropic.Anthropic | None = None

MODEL = "claude-sonnet-4-20250514"
MAX_TOKENS = 8192


def _get_client() -> anthropic.Anthropic:
    """Lazy-init Anthropic client."""
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY environment variable not set")
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def _call_claude(system: str, messages: list[dict], max_tokens: int = MAX_TOKENS) -> str:
    """Make a call to Claude and return the text response."""
    client = _get_client()
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    )
    return response.content[0].text


def analyze_rfe(rfe_text: str) -> dict:
    """Analyze an RFE document and return structured analysis.

    Args:
        rfe_text: Parsed text content of the RFE PDF.

    Returns:
        Dict with petition_type, deficiencies, documents_needed, etc.
    """
    logger.info("Analyzing RFE (%d chars)", len(rfe_text))
    messages = build_rfe_analysis_messages(rfe_text)
    raw = _call_claude(RFE_ANALYSIS_PROMPT, messages)

    # Parse JSON from response (Claude may wrap in markdown code block)
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

    try:
        analysis = json.loads(cleaned)
    except json.JSONDecodeError:
        logger.error("Failed to parse LLM analysis as JSON. Raw: %s", raw[:500])
        # Return a basic structure so the bot doesn't crash
        analysis = {
            "petition_type": "Unknown",
            "receipt_number": None,
            "response_deadline": None,
            "deficiencies": [
                {
                    "reason": "Could not parse structured analysis",
                    "uscis_concern": "See raw analysis below",
                    "documents_needed": [],
                }
            ],
            "general_notes": raw,
        }

    logger.info(
        "RFE analysis complete: %s, %d deficiencies",
        analysis.get("petition_type"),
        len(analysis.get("deficiencies", [])),
    )
    return analysis


def check_documents(rfe_analysis: dict, uploaded_docs: dict[str, str]) -> dict:
    """Check uploaded documents against what's needed.

    Args:
        rfe_analysis: The original analysis dict.
        uploaded_docs: Mapping of doc_name -> parsed text content.

    Returns:
        Dict with status, documents_received, still_needed, ready_to_draft.
    """
    logger.info("Checking %d uploaded docs against analysis", len(uploaded_docs))
    analysis_str = json.dumps(rfe_analysis, indent=2)
    messages = build_doc_check_messages(analysis_str, uploaded_docs)
    raw = _call_claude(DOC_CHECK_PROMPT, messages)

    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.error("Failed to parse doc check as JSON. Raw: %s", raw[:500])
        return {
            "status": "incomplete",
            "documents_received": [],
            "still_needed": [],
            "ready_to_draft": False,
        }


def draft_response(rfe_text: str, rfe_analysis: dict, all_docs: dict[str, str]) -> str:
    """Draft a complete RFE response letter.

    Args:
        rfe_text: Original RFE notice text.
        rfe_analysis: The structured analysis dict.
        all_docs: All supporting documents (name -> parsed text).

    Returns:
        Markdown-formatted response letter.
    """
    logger.info("Drafting RFE response letter")
    analysis_str = json.dumps(rfe_analysis, indent=2)
    messages = build_response_draft_messages(rfe_text, analysis_str, all_docs)
    return _call_claude(RESPONSE_DRAFT_PROMPT, messages, max_tokens=MAX_TOKENS)
