"""
UCLA CS32 Website Scraper
Fetches and parses course content, assignments, projects, and homeworks.
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
from dataclasses import dataclass, asdict
from typing import Optional


BASE_URL = "https://web.cs.ucla.edu/classes/winter26/cs32/"


@dataclass
class Assignment:
    type: str  # 'project' or 'homework'
    number: int
    title: str
    url: str
    due_date: Optional[str] = None
    content: Optional[str] = None


@dataclass
class Announcement:
    date: str
    text: str
    is_important: bool = False


class CS32Scraper:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })

    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a page."""
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return BeautifulSoup(response.text, 'html.parser')
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None

    def get_contents_page(self) -> Optional[BeautifulSoup]:
        """Fetch the main contents page."""
        url = urljoin(self.base_url, "contents.html")
        return self.fetch_page(url)

    def get_announcements_page(self) -> Optional[BeautifulSoup]:
        """Fetch the announcements page."""
        url = urljoin(self.base_url, "announcements.html")
        return self.fetch_page(url)

    def extract_announcements(self) -> list:
        """Extract announcements from the announcements page."""
        soup = self.get_announcements_page()
        if not soup:
            return []

        announcements = []
        text = soup.get_text()

        # Important keywords that trigger notifications
        important_keywords = [
            r'you may now turn in',
            r'now turn in',
            r'submission.*open',
            r'deadline.*extend',
            r'deadline.*change',
            r'spec.*posted',
            r'posted.*spec',
            r'cancel',
            r'emergency',
            r'important',
            r'midterm',
            r'final',
            r'exam',
        ]

        # Parse announcements - look for date patterns like "1/14/26:"
        date_pattern = r'(\d{1,2}/\d{1,2}/\d{2,4}):?\s*(.+?)(?=\d{1,2}/\d{1,2}/\d{2,4}:|$)'
        matches = re.findall(date_pattern, text, re.DOTALL)

        for date, content in matches:
            content = content.strip()
            if not content:
                continue

            # Check if this announcement is important
            is_important = any(
                re.search(kw, content, re.IGNORECASE)
                for kw in important_keywords
            )

            announcements.append(Announcement(
                date=date,
                text=content[:500],  # Limit length
                is_important=is_important
            ))

        return announcements

    def extract_assignments(self) -> dict:
        """Extract all assignments from the contents page."""
        soup = self.get_contents_page()
        if not soup:
            return {"projects": [], "homeworks": []}

        assignments = {"projects": [], "homeworks": []}

        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)

            # Match project links
            project_match = re.search(r'Projects/(\d+)/', href)
            if project_match:
                num = int(project_match.group(1))
                full_url = urljoin(self.base_url, href)
                assignments["projects"].append(Assignment(
                    type="project",
                    number=num,
                    title=text or f"Project {num}",
                    url=full_url
                ))

            # Match homework links
            homework_match = re.search(r'Homeworks/(\d+)/', href)
            if homework_match:
                num = int(homework_match.group(1))
                full_url = urljoin(self.base_url, href)
                assignments["homeworks"].append(Assignment(
                    type="homework",
                    number=num,
                    title=text or f"Homework {num}",
                    url=full_url
                ))

        # Remove duplicates and sort
        seen_projects = {}
        for p in assignments["projects"]:
            if p.number not in seen_projects:
                seen_projects[p.number] = p
        assignments["projects"] = sorted(seen_projects.values(), key=lambda x: x.number)

        seen_homeworks = {}
        for h in assignments["homeworks"]:
            if h.number not in seen_homeworks:
                seen_homeworks[h.number] = h
        assignments["homeworks"] = sorted(seen_homeworks.values(), key=lambda x: x.number)

        return assignments

    def fetch_assignment_content(self, assignment: Assignment) -> Assignment:
        """Fetch the full content of an assignment page."""
        soup = self.fetch_page(assignment.url)
        if not soup:
            return assignment

        # Extract due date
        text = soup.get_text()
        due_patterns = [
            r'[Dd]ue:?\s*(\d{1,2}:\d{2}\s*(?:AM|PM)?\s+\w+,?\s+\w+\s+\d{1,2})',
            r'(\d{1,2}:\d{2}\s*(?:AM|PM)\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+\w+\s+\d{1,2})',
        ]
        for pattern in due_patterns:
            match = re.search(pattern, text)
            if match:
                assignment.due_date = match.group(1)
                break

        # Extract main content (clean text)
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        assignment.content = soup.get_text(separator='\n', strip=True)
        return assignment

    def get_all_data(self, include_content: bool = False) -> dict:
        """Get all assignments, optionally with full content."""
        assignments = self.extract_assignments()

        if include_content:
            for project in assignments["projects"]:
                self.fetch_assignment_content(project)
            for homework in assignments["homeworks"]:
                self.fetch_assignment_content(homework)

        return {
            "base_url": self.base_url,
            "projects": [asdict(p) for p in assignments["projects"]],
            "homeworks": [asdict(h) for h in assignments["homeworks"]]
        }


if __name__ == "__main__":
    import json

    scraper = CS32Scraper()
    data = scraper.get_all_data(include_content=True)
    print(json.dumps(data, indent=2))
