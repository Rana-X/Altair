# Implementation Map: Slack RFE Analysis Bot

## Architecture

```
slack-rfe-bot/
├── app.py                          # Entry point. Registers listeners, starts SocketMode
├── handlers/
│   ├── __init__.py
│   └── file_handler.py             # Slack file_shared + message events. Routes uploads
├── services/
│   ├── __init__.py
│   ├── reducto_service.py          # Reducto SDK: upload file → parse → return text
│   └── llm_service.py              # Anthropic Claude: analyze RFE, draft responses
├── prompts/
│   ├── __init__.py
│   └── rfe_analysis.py             # System prompts for RFE analysis + response drafting
├── utils/
│   ├── __init__.py
│   └── slack_helpers.py            # Download files from Slack, send threaded messages
├── requirements.txt
├── .env.example
└── CONVERSATION_FLOW.md            # Sample conversation walkthrough
```

## What we took from bolt-python-ai-chatbot

### Kept (patterns, not files):
- **slack-bolt App + SocketMode** startup pattern from `app.py`
- **Listener registration** pattern from `listeners/__init__.py`
- **Thread reply retrieval** via `conversations_replies()` from `app_mentioned.py`
- **"Thinking..." → update** UX pattern from event handlers
- **Anthropic provider** message format from `ai/providers/anthropic.py`

### Deleted / Not used:
- `ai/providers/openai.py` — not needed, Claude only
- `ai/providers/vertexai.py` — not needed
- `ai/providers/base_provider.py` — over-abstraction for single provider
- `state_store/` — replaced with in-memory conversation state
- `listeners/commands/` — no slash commands needed
- `listeners/actions/` — no model picker needed
- `listeners/functions/` — no workflow builder integration
- `listeners/events/app_home_opened.py` — no home tab needed
- `app_oauth.py` — not needed for MVP
- `manifest.json` — replaced with our own (needs `files:read` scope)

## How the pieces connect

```
User uploads PDF in Slack
        │
        ▼
file_handler.py (file_shared event)
        │
        ├─→ slack_helpers.download_slack_file()  →  gets file bytes
        │
        ├─→ reducto_service.parse_pdf()          →  structured text
        │
        ├─→ llm_service.analyze_rfe()            →  denial reason + needed docs
        │           uses prompts/rfe_analysis.py
        │
        └─→ slack_helpers.send_threaded_message() → response in thread
                    │
                    ▼
            User uploads supporting docs (loop back to file_handler)
                    │
                    ▼
            llm_service.draft_response()          → response letter
                    │
                    ▼
            slack_helpers.send_threaded_message()  → letter in thread
```

## Conversation State (in-memory)

```python
# Keyed by channel_id:thread_ts
{
    "C123:1234567890.123456": {
        "stage": "awaiting_docs",        # rfe_uploaded | awaiting_docs | drafting
        "rfe_text": "...",               # Parsed RFE content
        "rfe_analysis": {...},           # LLM analysis result
        "needed_docs": ["I-20", ...],    # What's still needed
        "uploaded_docs": {               # What's been provided
            "I-20": "parsed text...",
        },
        "thread_ts": "1234567890.123456"
    }
}
```

## Slack App Scopes Required

Bot Token Scopes:
- `app_mentions:read` — detect @mentions
- `channels:history` — read channel messages
- `chat:write` — post messages
- `files:read` — download uploaded files
- `im:history` — DM history
- `im:read` / `im:write` — DM access
- `groups:history` — private channel history

Event Subscriptions:
- `message.channels`
- `message.groups`
- `message.im`
- `file_shared`
- `app_mention`
