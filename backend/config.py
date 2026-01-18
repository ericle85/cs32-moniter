"""
Configuration for UCLA CS32 Monitor
Set environment variables or create a .env file with your API keys.
"""

import os
from pathlib import Path

# Load .env file if it exists
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip())

# Base directory
BASE_DIR = Path(__file__).parent

# UCLA CS32 Course URL
COURSE_URL = "https://web.cs.ucla.edu/classes/winter26/cs32/"

# State file - tracks known assignments
STATE_FILE = BASE_DIR / "state.json"

# Gemini API Key (get from https://makersuite.google.com/app/apikey)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "your-gemini-api-key-here")

# Discord Webhook URL (Server Settings > Integrations > Webhooks)
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "your-discord-webhook-url-here")

# Check interval in seconds (3600 = 1 hour)
CHECK_INTERVAL = 3600

# Summary settings
MAX_CONTENT_LENGTH = 15000  # Max characters to send to Gemini for summarization
