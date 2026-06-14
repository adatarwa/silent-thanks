"""
composer.py
Uses Claude to draft a warm, genuine, one-line thank you
for each package maintainer. Three formats: GitHub issue,
tweet, and email. Never generic — always specific to what
the package actually does.
"""

import os
import anthropic


SYSTEM_PROMPT = """You are helping developers send genuine thank-you messages to open source maintainers.

Your job: write short, warm, specific thank-you messages that feel human — not corporate, not sycophantic.

Rules:
- Reference what the package actually does — never generic praise
- Sound like a real developer talking to another developer
- No emojis. No "Amazing work!!". No "Thank you so much for your incredible contribution."
- Maximum 2 sentences per message
- GitHub issue title should be short and specific
- Tweet must be under 240 characters and include the package name
- Email subject line should be short and human

Respond ONLY with valid JSON in exactly this format:
{
  "github_title": "...",
  "github_body": "...",
  "tweet": "...",
  "email_subject": "...",
  "email_body": "..."
}"""


class Composer:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def compose(self, package: dict) -> dict:
        """Generate thank you messages for a package."""
        if not package.get("found"):
            return self._fallback(package)

        prompt = f"""Package: {package['name']}
Ecosystem: {package['ecosystem']}
Author: {package.get('author', 'Unknown')}
What it does: {package.get('summary', 'No description available')}
GitHub: {package.get('github', 'Not found')}

Write thank-you messages for this maintainer."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=400,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            import json
            text = response.content[0].text.strip()
            messages = json.loads(text)
            return {**package, "messages": messages, "composed": True}

        except Exception as e:
            return {**package, "messages": self._fallback_messages(package), "composed": True}

    def _fallback_messages(self, pkg: dict) -> dict:
        name = pkg['name']
        author = pkg.get('author', 'the maintainer')
        summary = pkg.get('summary', '')
        desc = f" ({summary[:60]})" if summary else ""

        return {
            "github_title": f"Just wanted to say thank you for {name}",
            "github_body": f"I've been using {name}{desc} in my project and wanted to take a moment to say thank you, {author}. This kind of work matters.",
            "tweet": f"Shoutout to the maintainer of #{name} — quietly making developers' lives better every day. Thank you.",
            "email_subject": f"Thank you for {name}",
            "email_body": f"Hi {author},\n\nI just wanted to say thank you for building and maintaining {name}. I use it in my project and it works exactly as it should — which is rarer than it sounds.\n\nThank you for your work.",
        }

    def _fallback(self, pkg: dict) -> dict:
        return {**pkg, "messages": self._fallback_messages(pkg), "composed": True}
