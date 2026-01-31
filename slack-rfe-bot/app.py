"""Slack RFE Analysis Bot — main entry point.

Receives PDF uploads in Slack, parses them with Reducto, analyzes with Claude,
and guides paralegals through document collection and response drafting.

Usage:
    1. Copy .env.example to .env and fill in credentials
    2. pip install -r requirements.txt
    3. python app.py
"""

import logging
import os

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from handlers import file_handler

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize Slack app
app = App(token=os.environ.get("SLACK_BOT_TOKEN"))

# Register all event handlers
file_handler.register(app)


# Simple health check / startup confirmation
@app.event("app_home_opened")
def handle_home(event, client):
    """Show a simple home tab so users know the bot is alive."""
    client.views_publish(
        user_id=event["user"],
        view={
            "type": "home",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            "*RFE Analysis Bot*\n\n"
                            "Upload an RFE notice (PDF) to any channel I'm in, "
                            "and I'll analyze it and guide you through the response.\n\n"
                            "*How to use:*\n"
                            "1. Upload the RFE PDF in a channel\n"
                            "2. I'll analyze it and list needed documents\n"
                            "3. Upload supporting documents in the same thread\n"
                            "4. Type `draft` to generate a response letter"
                        ),
                    },
                }
            ],
        },
    )


if __name__ == "__main__":
    # Validate required env vars at startup
    required_vars = ["SLACK_BOT_TOKEN", "SLACK_APP_TOKEN", "ANTHROPIC_API_KEY", "REDUCTO_API_KEY"]
    missing = [v for v in required_vars if not os.environ.get(v)]
    if missing:
        logger.error("Missing required environment variables: %s", ", ".join(missing))
        logger.error("Copy .env.example to .env and fill in your credentials.")
        exit(1)

    logger.info("Starting RFE Analysis Bot...")
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    handler.start()
