"""
main.py
silent-thanks — CLI entry point.
Scans your dependencies and drafts thank-you messages
for every maintainer who made your project possible.

Usage:
  python main.py requirements.txt
  python main.py package.json
  python main.py requirements.txt package.json
"""

import sys
import os
import webbrowser
import urllib.parse
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor, as_completed

load_dotenv()

from core.scanner import Scanner
from core.lookup import Lookup
from core.composer import Composer


# Terminal colors
PURPLE  = "\033[95m"
CYAN    = "\033[96m"
GREEN   = "\033[92m"
YELLOW  = "\033[93m"
GRAY    = "\033[90m"
BOLD    = "\033[1m"
RESET   = "\033[0m"
DIM     = "\033[2m"


def header():
    print(f"""
{PURPLE}{BOLD}  🤫 silent-thanks{RESET}
{GRAY}  Say thank you to the people who built your tools.{RESET}
""")


def print_package(pkg: dict, idx: int, total: int):
    name = pkg['name']
    author = pkg.get('author', 'Unknown')
    github = pkg.get('github', '')
    msgs = pkg.get('messages', {})

    print(f"{CYAN}{BOLD}[{idx}/{total}] {name}{RESET} {GRAY}by {author}{RESET}")
    if github:
        print(f"  {DIM}→ {github}{RESET}")

    print()
    print(f"  {YELLOW}GitHub issue:{RESET}")
    print(f"  {BOLD}{msgs.get('github_title','')}{RESET}")
    print(f"  {msgs.get('github_body','')}")
    print()
    print(f"  {YELLOW}Tweet:{RESET}")
    print(f"  {msgs.get('tweet','')}")
    print()
    print(f"  {YELLOW}Email:{RESET}")
    print(f"  Subject: {msgs.get('email_subject','')}")
    print(f"  {msgs.get('email_body','')}")
    print()


def prompt_actions(pkg: dict):
    """Let user take action on each package."""
    msgs = pkg.get('messages', {})
    github = pkg.get('github', '')

    print(f"  {GRAY}What do you want to do?{RESET}")
    options = []
    if github:
        options.append(("g", "Open GitHub to post issue"))
    options.append(("t", "Open Twitter/X to tweet"))
    if pkg.get('email'):
        options.append(("e", "Open email"))
    options.append(("s", "Skip"))
    options.append(("q", "Quit"))

    for key, label in options:
        print(f"  {CYAN}[{key}]{RESET} {label}")

    choice = input(f"\n  {BOLD}>{RESET} ").strip().lower()

    if choice == "g" and github:
        title = urllib.parse.quote(msgs.get('github_title', ''))
        body = urllib.parse.quote(msgs.get('github_body', ''))
        url = f"{github}/issues/new?title={title}&body={body}"
        webbrowser.open(url)
        print(f"  {GREEN}✓ Opened GitHub{RESET}\n")

    elif choice == "t":
        tweet = urllib.parse.quote(msgs.get('tweet', ''))
        webbrowser.open(f"https://twitter.com/intent/tweet?text={tweet}")
        print(f"  {GREEN}✓ Opened Twitter/X{RESET}\n")

    elif choice == "e" and pkg.get('email'):
        subject = urllib.parse.quote(msgs.get('email_subject', ''))
        body = urllib.parse.quote(msgs.get('email_body', ''))
        webbrowser.open(f"mailto:{pkg['email']}?subject={subject}&body={body}")
        print(f"  {GREEN}✓ Opened email{RESET}\n")

    elif choice == "q":
        print(f"\n{PURPLE}  Thank you for saying thank you. 🤫{RESET}\n")
        sys.exit(0)

    print(f"  {'─' * 50}\n")


def main():
    header()

    if len(sys.argv) < 2:
        print(f"  {YELLOW}Usage:{RESET} python main.py requirements.txt [package.json]\n")
        sys.exit(1)

    if not os.getenv("ANTHROPIC_API_KEY"):
        print(f"  {YELLOW}⚠  ANTHROPIC_API_KEY not set.{RESET}")
        print("  Copy .env.example to .env and add your key.\n")
        sys.exit(1)

    scanner = Scanner()
    lookup  = Lookup()
    composer = Composer()

    # Scan all provided files
    all_packages = []
    for filepath in sys.argv[1:]:
        try:
            pkgs = scanner.scan(filepath)
            print(f"  {GREEN}✓{RESET} Found {len(pkgs)} packages in {filepath}")
            all_packages.extend(pkgs)
        except Exception as e:
            print(f"  {YELLOW}✗{RESET} Could not read {filepath}: {e}")

    if not all_packages:
        print("\n  No packages found. Check your file paths.\n")
        sys.exit(1)

    # Deduplicate
    seen = set()
    unique = []
    for p in all_packages:
        if p['name'] not in seen:
            seen.add(p['name'])
            unique.append(p)

    print(f"\n  {BOLD}Looking up {len(unique)} maintainers...{RESET}\n")

    # Parallel lookup
    enriched = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(lookup.lookup, p): p for p in unique}
        for future in as_completed(futures):
            enriched.append(future.result())

    # Only keep packages where we found maintainer info
    found = [p for p in enriched if p.get('found')]
    print(f"  {GREEN}✓{RESET} Found maintainer info for {len(found)}/{len(unique)} packages\n")
    print(f"  {BOLD}Drafting thank-you messages...{RESET}\n")

    # Compose messages (parallel)
    composed = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = {ex.submit(composer.compose, p): p for p in found}
        for future in as_completed(futures):
            composed.append(future.result())

    print(f"  {'─' * 50}\n")

    # Present each one and let user act
    for i, pkg in enumerate(composed, 1):
        print_package(pkg, i, len(composed))
        prompt_actions(pkg)

    print(f"\n{PURPLE}{BOLD}  All done. You made someone's day. 🤫{RESET}\n")


if __name__ == "__main__":
    main()
