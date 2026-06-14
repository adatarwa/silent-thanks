# 🤫 silent-thanks

**Say thank you to the people who built your tools.**

You use dozens of open source packages every day. Someone built each one — nights, weekends, for free. `silent-thanks` scans your `requirements.txt` or `package.json`, finds every maintainer, and drafts a genuine thank-you message you can send with one click.

---

## What it does

1. Scans your `requirements.txt` and/or `package.json`
2. Looks up every maintainer from PyPI and npm
3. Uses AI to draft a personal, specific thank-you — not a generic template
4. Opens GitHub, Twitter/X, or email so you can send it in one click

---

## Demo

```
🤫 silent-thanks

✓ Found 12 packages in requirements.txt
✓ Found maintainer info for 11/12 packages

  Drafting thank-you messages...

──────────────────────────────────────────────────

[1/11] requests  by Kenneth Reitz
  → https://github.com/psf/requests

  GitHub issue:
  "Thank you for making HTTP feel human"
  I've been using requests for years and wanted to say — the API
  design is genuinely one of the best in any language. Thank you.

  Tweet:
  Shoutout to @kennethreitz for #requests — HTTP in Python
  shouldn't be this elegant, but it is. Thank you.

  Email:
  Subject: Thank you for requests
  Hi Kenneth, I just wanted to say thank you for requests...

  [g] Open GitHub to post issue
  [t] Open Twitter/X to tweet
  [e] Open email
  [s] Skip
```

---

## Installation

```bash
git clone https://github.com/adatarwa/silent-thanks.git
cd silent-thanks
pip install -r requirements.txt
cp .env.example .env
# Add your Anthropic API key to .env
```

Get a free API key at [console.anthropic.com](https://console.anthropic.com)

---

## Usage

**CLI — scan one or both files:**
```bash
python main.py requirements.txt
python main.py package.json
python main.py requirements.txt package.json
```

**Web app — paste and click:**
```bash
python app.py
# Open http://localhost:5000
```

---

## How it works

```
requirements.txt / package.json
        │
        ▼
   scanner.py        — extracts package names
        │
        ▼
   lookup.py         — fetches maintainer info from PyPI + npm
        │
        ▼
   composer.py       — Claude drafts a personal thank-you
        │
        ▼
   main.py / app.py  — you send it in one click
```

**Privacy:** Nothing is sent anywhere except the PyPI/npm public APIs and the Claude API for message drafting. Your code never leaves your machine.

---

## Project structure

```
silent-thanks/
├── core/
│   ├── scanner.py     — reads requirements.txt + package.json
│   ├── lookup.py      — PyPI + npm maintainer lookup
│   └── composer.py    — Claude API message drafting
├── main.py            — CLI interface
├── app.py             — web interface (Flask)
├── requirements.txt
└── .env.example
```

---

## Roadmap

- [ ] `Gemfile` support (Ruby)
- [ ] `Cargo.toml` support (Rust)
- [ ] `go.mod` support (Go)
- [ ] GitHub Action — runs automatically on every push
- [ ] Weekly scheduler — thank one maintainer every Monday
- [ ] Hall of fame — public page of thank-yous sent

---

## Contributing

The best contributions:
- Support for more package ecosystems
- Better message templates
- Translations (thank maintainers in their own language)

---

## Why

Open source is the foundation everything is built on. The people who maintain it rarely hear that their work matters. This tool makes it take 10 seconds instead of never.

---

## License

MIT

---

*Built with [Claude](https://anthropic.com)*
