"""
scanner.py
Reads requirements.txt and/or package.json and returns
a clean list of package names to look up.
"""

import json
import re
from pathlib import Path


class Scanner:
    def scan(self, path: str) -> list[dict]:
        """
        Scan a requirements.txt or package.json file.
        Returns list of {name, version, ecosystem}
        """
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if p.name == "requirements.txt":
            return self._scan_requirements(p)
        elif p.name == "package.json":
            return self._scan_package_json(p)
        else:
            raise ValueError(f"Unsupported file: {p.name}. Use requirements.txt or package.json")

    def _scan_requirements(self, path: Path) -> list[dict]:
        packages = []
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            # Strip version specifiers: requests>=2.0 → requests
            match = re.match(r"^([A-Za-z0-9_\-\.]+)", line)
            if match:
                packages.append({
                    "name": match.group(1).lower(),
                    "ecosystem": "pypi",
                })
        return packages

    def _scan_package_json(self, path: Path) -> list[dict]:
        data = json.loads(path.read_text())
        packages = []
        for section in ["dependencies", "devDependencies"]:
            for name in data.get(section, {}).keys():
                if name.startswith("@"):
                    # Scoped package e.g. @types/node
                    packages.append({"name": name, "ecosystem": "npm"})
                else:
                    packages.append({"name": name.lower(), "ecosystem": "npm"})
        return packages
