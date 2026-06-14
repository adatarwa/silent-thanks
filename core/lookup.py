"""
lookup.py
Fetches maintainer info for packages from PyPI and npm.
Finds: GitHub repo, author name, author email, Twitter handle.
All public data from official registries — no scraping.
"""

import requests
import re
from typing import Optional


PYPI_URL = "https://pypi.org/pypi/{package}/json"
NPM_URL  = "https://registry.npmjs.org/{package}"

TIMEOUT = 6


class Lookup:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "silent-thanks/1.0 (github.com/yourusername/silent-thanks)"})

    def lookup(self, package: dict) -> dict:
        """
        Enrich a package dict with maintainer info.
        Returns the package dict with added fields.
        """
        if package["ecosystem"] == "pypi":
            return self._lookup_pypi(package)
        elif package["ecosystem"] == "npm":
            return self._lookup_npm(package)
        return package

    def _lookup_pypi(self, pkg: dict) -> dict:
        try:
            r = self.session.get(PYPI_URL.format(package=pkg["name"]), timeout=TIMEOUT)
            if r.status_code != 200:
                return {**pkg, "found": False}
            data = r.json()["info"]

            github = self._extract_github(
                data.get("project_urls") or {},
                data.get("home_page") or "",
            )

            return {
                **pkg,
                "found": True,
                "author": data.get("author") or data.get("maintainer") or "Unknown",
                "email": data.get("author_email") or data.get("maintainer_email"),
                "github": github,
                "summary": (data.get("summary") or "")[:120],
                "downloads": None,  # PyPI doesn't expose this in the main API
            }
        except Exception as e:
            return {**pkg, "found": False, "error": str(e)}

    def _lookup_npm(self, pkg: dict) -> dict:
        try:
            r = self.session.get(NPM_URL.format(package=pkg["name"]), timeout=TIMEOUT)
            if r.status_code != 200:
                return {**pkg, "found": False}
            data = r.json()

            latest_ver = data.get("dist-tags", {}).get("latest", "")
            latest = data.get("versions", {}).get(latest_ver, {})
            author = data.get("author") or latest.get("author") or {}

            if isinstance(author, str):
                author_name = author
                author_email = None
            else:
                author_name = author.get("name", "Unknown")
                author_email = author.get("email")

            github = self._extract_github(
                {"Homepage": data.get("homepage", "")},
                data.get("repository", {}).get("url", "") if isinstance(data.get("repository"), dict) else "",
            )

            return {
                **pkg,
                "found": True,
                "author": author_name,
                "email": author_email,
                "github": github,
                "summary": (data.get("description") or "")[:120],
            }
        except Exception as e:
            return {**pkg, "found": False, "error": str(e)}

    def _extract_github(self, urls: dict, fallback: str) -> Optional[str]:
        """Pull a github.com/owner/repo URL from any field."""
        all_text = " ".join(list(urls.values()) + [fallback])
        match = re.search(r"github\.com[/:]([A-Za-z0-9_\-]+/[A-Za-z0-9_\-\.]+)", all_text)
        if match:
            slug = match.group(1).rstrip(".git")
            return f"https://github.com/{slug}"
        return None
