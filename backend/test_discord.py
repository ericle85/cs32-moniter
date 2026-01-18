"""
Quick test script to verify Discord webhook is working.
"""

import requests
from config import DISCORD_WEBHOOK_URL

def send_test_message():
    if not DISCORD_WEBHOOK_URL or DISCORD_WEBHOOK_URL == "your-discord-webhook-url-here":
        print("Error: Discord webhook URL not configured!")
        print("Edit your .env file and add DISCORD_WEBHOOK_URL")
        return False

    payload = {
        "content": "Hello World! 🎉 Your CS32 Monitor is connected!"
    }

    try:
        response = requests.post(
            DISCORD_WEBHOOK_URL,
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        print("Message sent successfully!")
        return True
    except requests.RequestException as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    send_test_message()
