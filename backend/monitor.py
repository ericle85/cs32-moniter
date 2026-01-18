"""
UCLA CS32 Assignment Monitor
Checks for new assignments, generates summaries with Gemini, and sends Discord notifications.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
import google.generativeai as genai

from scraper import CS32Scraper, Assignment, Announcement
from config import (
    COURSE_URL,
    STATE_FILE,
    GEMINI_API_KEY,
    DISCORD_WEBHOOK_URL,
    CHECK_INTERVAL,
    MAX_CONTENT_LENGTH,
)


class AssignmentMonitor:
    def __init__(self):
        self.scraper = CS32Scraper(COURSE_URL)
        self.state_file = Path(STATE_FILE)
        self.setup_gemini()

    def setup_gemini(self):
        """Initialize Gemini API."""
        if GEMINI_API_KEY and GEMINI_API_KEY != "your-gemini-api-key-here":
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel('gemini-3-flash-preview')
        else:
            self.model = None
            print("Warning: Gemini API key not configured. Summaries will be disabled.")

    def load_state(self) -> dict:
        """Load the current state (known assignments and announcements)."""
        if self.state_file.exists():
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {"projects": [], "homeworks": [], "seen_announcements": [], "last_check": None}

    def save_state(self, state: dict):
        """Save the current state."""
        state["last_check"] = datetime.now().isoformat()
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)

    def get_known_assignments(self, state: dict) -> set:
        """Get set of known assignment identifiers."""
        known = set()
        for p in state.get("projects", []):
            known.add(f"project_{p}")
        for h in state.get("homeworks", []):
            known.add(f"homework_{h}")
        return known

    def generate_summary(self, assignment_type: str, number: int, content: str) -> str:
        """Generate a summary using Gemini API."""
        if not self.model:
            return "Summary unavailable (Gemini API not configured)"

        # Truncate content if too long
        if len(content) > MAX_CONTENT_LENGTH:
            content = content[:MAX_CONTENT_LENGTH] + "\n...[truncated]"

        prompt = f"""Summarize this UCLA CS32 {assignment_type} {number} in this exact format:

**Objective:** [1-2 sentences describing what the student must do]

**Critical Warnings:**
[Only list mistakes that could result in a 0 or major point loss. Be very brief - one line each. Examples: wrong file names, forbidden functions, missing requirements that cause auto-fail. If none, say "None"]

Be extremely concise. No fluff. Under 125 words total.

End with a concise fun fact about c++.

Assignment content:
{content}"""

        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating summary: {e}")
            return f"Summary generation failed: {e}"

    def send_discord_notification(self, title: str, summary: str, url: str, due_date: Optional[str] = None):
        """Send a notification to Discord."""
        if not DISCORD_WEBHOOK_URL or DISCORD_WEBHOOK_URL == "your-discord-webhook-url-here":
            print("Discord webhook not configured. Skipping notification.")
            print(f"Would have sent: {title}")
            return

        # Build description with due date at top
        description = ""
        if due_date:
            description = f"**Due:** {due_date}\n\n"
        description += summary[:1900] if len(summary) > 1900 else summary

        embed = {
            "title": f"New: {title}",
            "description": description,
            "url": url,
            "color": 0x2563eb
        }

        payload = {
            "embeds": [embed]
        }

        try:
            response = requests.post(
                DISCORD_WEBHOOK_URL,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            print(f"Discord notification sent for: {title}")
        except requests.RequestException as e:
            print(f"Error sending Discord notification: {e}")

    def send_announcement_notification(self, announcement: Announcement):
        """Send a Discord notification for an important announcement."""
        if not DISCORD_WEBHOOK_URL or DISCORD_WEBHOOK_URL == "your-discord-webhook-url-here":
            print(f"Would have sent announcement: {announcement.text[:50]}...")
            return

        embed = {
            "title": f"Announcement ({announcement.date})",
            "description": announcement.text,
            "color": 0xf59e0b  # Orange/amber for announcements
        }

        payload = {"embeds": [embed]}

        try:
            response = requests.post(
                DISCORD_WEBHOOK_URL,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            print(f"Announcement notification sent: {announcement.date}")
        except requests.RequestException as e:
            print(f"Error sending announcement notification: {e}")

    def check_for_updates(self) -> tuple:
        """Check for new assignments and announcements."""
        print(f"[{datetime.now().isoformat()}] Checking for updates...")

        # Load current state
        state = self.load_state()
        known = self.get_known_assignments(state)
        seen_announcements = set(state.get("seen_announcements", []))

        # Fetch current assignments
        assignments = self.scraper.extract_assignments()
        new_assignments = []

        # Check projects
        for project in assignments["projects"]:
            key = f"project_{project.number}"
            if key not in known:
                print(f"New project found: Project {project.number}")
                self.scraper.fetch_assignment_content(project)
                new_assignments.append(project)

        # Check homeworks
        for homework in assignments["homeworks"]:
            key = f"homework_{homework.number}"
            if key not in known:
                print(f"New homework found: Homework {homework.number}")
                self.scraper.fetch_assignment_content(homework)
                new_assignments.append(homework)

        # Check announcements
        announcements = self.scraper.extract_announcements()
        new_announcements = []
        for ann in announcements:
            # Create unique key from date + first 50 chars of text
            key = f"{ann.date}:{ann.text[:50]}"
            if key not in seen_announcements and ann.is_important:
                print(f"New important announcement: {ann.date}")
                new_announcements.append(ann)
            seen_announcements.add(key)

        # Update state
        state["projects"] = [p.number for p in assignments["projects"]]
        state["homeworks"] = [h.number for h in assignments["homeworks"]]
        state["seen_announcements"] = list(seen_announcements)
        self.save_state(state)

        return new_assignments, new_announcements

    def process_new_assignments(self, new_assignments: list):
        """Generate summaries and send notifications for new assignments."""
        for assignment in new_assignments:
            print(f"Processing: {assignment.type} {assignment.number}")

            # Generate summary
            summary = self.generate_summary(
                assignment.type,
                assignment.number,
                assignment.content or "No content available"
            )

            # Send Discord notification - just use simple "Project 1" or "Homework 1"
            title = f"{assignment.type.capitalize()} {assignment.number}"

            self.send_discord_notification(
                title=title,
                summary=summary,
                url=assignment.url,
                due_date=assignment.due_date
            )

    def run_once(self):
        """Run a single check."""
        new_assignments, new_announcements = self.check_for_updates()

        if new_assignments:
            print(f"Found {len(new_assignments)} new assignment(s)!")
            self.process_new_assignments(new_assignments)

        if new_announcements:
            print(f"Found {len(new_announcements)} new announcement(s)!")
            for ann in new_announcements:
                self.send_announcement_notification(ann)

        if not new_assignments and not new_announcements:
            print("No new updates found.")

    def run_continuous(self):
        """Run continuously with periodic checks."""
        print(f"Starting continuous monitoring (checking every {CHECK_INTERVAL} seconds)...")
        while True:
            try:
                self.run_once()
            except Exception as e:
                print(f"Error during check: {e}")

            print(f"Next check in {CHECK_INTERVAL} seconds...")
            time.sleep(CHECK_INTERVAL)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="UCLA CS32 Assignment Monitor")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--reset", action="store_true", help="Reset state (forget known assignments)")
    args = parser.parse_args()

    monitor = AssignmentMonitor()

    if args.reset:
        if monitor.state_file.exists():
            monitor.state_file.unlink()
            print("State reset. All assignments will be treated as new on next check.")
        return

    if args.once:
        monitor.run_once()
    else:
        monitor.run_continuous()


if __name__ == "__main__":
    main()
