"""
app.py
silent-thanks web interface.
Paste your requirements.txt or package.json,
get thank-you messages for every maintainer.

Run: python app.py
Then open: http://localhost:5000
"""

import os
import json
import tempfile
from pathlib import Path
from flask import Flask, render_template_string, request, jsonify
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor

load_dotenv()

from core.scanner import Scanner
from core.lookup import Lookup
from core.composer import Composer

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>silent-thanks</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0d0d1a; color: #e0d8f0; min-height: 100vh; }
  .wrap { max-width: 720px; margin: 0 auto; padding: 3rem 1.5rem; }
  h1 { font-size: 1.6rem; font-weight: 500; color: #c4a8ff; margin-bottom: 0.4rem; }
  .sub { font-size: 14px; color: #666; margin-bottom: 2rem; }
  .tabs { display: flex; gap: 8px; margin-bottom: 1rem; }
  .tab { padding: 6px 16px; border-radius: 6px; border: 1px solid #2a2a4a; background: transparent; color: #888; cursor: pointer; font-size: 13px; transition: all 0.15s; }
  .tab.active { background: #2a1a4a; border-color: #6a3adf; color: #c4a8ff; }
  textarea { width: 100%; height: 180px; background: #111126; border: 1px solid #2a2a4a; border-radius: 10px; color: #e0d8f0; padding: 14px; font-family: monospace; font-size: 13px; resize: vertical; outline: none; transition: border-color 0.2s; }
  textarea:focus { border-color: #6a3adf; }
  .btn { background: #5a2aba; color: #fff; border: none; padding: 10px 28px; border-radius: 8px; font-size: 14px; cursor: pointer; margin-top: 1rem; transition: background 0.15s; }
  .btn:hover { background: #7a4ade; }
  .btn:disabled { opacity: 0.4; cursor: not-allowed; }
  .status { font-size: 13px; color: #666; margin-top: 1rem; min-height: 20px; }
  .results { margin-top: 2rem; }
  .pkg-card { background: #111126; border: 1px solid #2a2a4a; border-radius: 12px; padding: 1.25rem; margin-bottom: 1rem; }
  .pkg-header { display: flex; align-items: baseline; gap: 10px; margin-bottom: 1rem; }
  .pkg-name { font-size: 15px; font-weight: 500; color: #c4a8ff; }
  .pkg-author { font-size: 12px; color: #555; }
  .msg-label { font-size: 11px; color: #6a3adf; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 5px; margin-top: 12px; }
  .msg-text { font-size: 13px; color: #bbb; line-height: 1.6; background: #0d0d1a; padding: 10px 12px; border-radius: 8px; }
  .action-row { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
  .act-btn { font-size: 12px; padding: 5px 14px; border-radius: 6px; border: 1px solid #2a2a4a; background: transparent; color: #888; cursor: pointer; transition: all 0.15s; text-decoration: none; display: inline-block; }
  .act-btn:hover { border-color: #6a3adf; color: #c4a8ff; }
  .footer { margin-top: 3rem; font-size: 12px; color: #333; text-align: center; }
</style>
</head>
<body>
<div class="wrap">
  <h1>🤫 silent-thanks</h1>
  <p class="sub">Paste your dependencies. Say thank you to the people who built your tools.</p>

  <div class="tabs">
    <button class="tab active" onclick="setTab('requirements.txt')">requirements.txt</button>
    <button class="tab" onclick="setTab('package.json')">package.json</button>
  </div>

  <textarea id="content" placeholder="Paste your requirements.txt or package.json here..."></textarea>
  <br>
  <button class="btn" id="go-btn" onclick="run()">Find my maintainers →</button>
  <div class="status" id="status"></div>
  <div class="results" id="results"></div>

  <div class="footer">open source · <a href="https://github.com/adatarwa/silent-thanks" style="color:#333;">github</a></div>
</div>

<script>
let currentFile = 'requirements.txt';

function setTab(name) {
  currentFile = name;
  document.querySelectorAll('.tab').forEach((t,i) => {
    t.classList.toggle('active', (i===0 && name==='requirements.txt') || (i===1 && name==='package.json'));
  });
}

async function run() {
  const content = document.getElementById('content').value.trim();
  if (!content) return;
  const btn = document.getElementById('go-btn');
  const status = document.getElementById('status');
  const results = document.getElementById('results');

  btn.disabled = true;
  results.innerHTML = '';
  status.textContent = 'Scanning packages...';

  try {
    const res = await fetch('/analyze', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({content, filename: currentFile})
    });
    const data = await res.json();

    if (data.error) { status.textContent = '✗ ' + data.error; return; }

    status.textContent = `Found ${data.packages.length} maintainers. Drafting messages...`;

    const res2 = await fetch('/compose', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({packages: data.packages})
    });
    const data2 = await res2.json();

    status.textContent = `Done — ${data2.results.length} thank-you messages ready.`;
    renderResults(data2.results);

  } catch(e) {
    status.textContent = 'Something went wrong. Check the console.';
    console.error(e);
  } finally {
    btn.disabled = false;
  }
}

function renderResults(pkgs) {
  const el = document.getElementById('results');
  el.innerHTML = pkgs.map(pkg => {
    const msgs = pkg.messages || {};
    const github = pkg.github || '';
    const email = pkg.email || '';

    const githubUrl = github
      ? `${github}/issues/new?title=${encodeURIComponent(msgs.github_title||'')}&body=${encodeURIComponent(msgs.github_body||'')}`
      : '';
    const tweetUrl = `https://twitter.com/intent/tweet?text=${encodeURIComponent(msgs.tweet||'')}`;
    const emailUrl = email
      ? `mailto:${email}?subject=${encodeURIComponent(msgs.email_subject||'')}&body=${encodeURIComponent(msgs.email_body||'')}`
      : '';

    return `
    <div class="pkg-card">
      <div class="pkg-header">
        <span class="pkg-name">${pkg.name}</span>
        <span class="pkg-author">by ${pkg.author || 'Unknown'}</span>
      </div>
      <div class="msg-label">GitHub issue</div>
      <div class="msg-text"><strong>${msgs.github_title||''}</strong><br>${msgs.github_body||''}</div>
      <div class="msg-label">Tweet</div>
      <div class="msg-text">${msgs.tweet||''}</div>
      <div class="msg-label">Email</div>
      <div class="msg-text"><strong>${msgs.email_subject||''}</strong><br>${msgs.email_body||''}</div>
      <div class="action-row">
        ${githubUrl ? `<a class="act-btn" href="${githubUrl}" target="_blank">Open GitHub issue</a>` : ''}
        <a class="act-btn" href="${tweetUrl}" target="_blank">Tweet this</a>
        ${emailUrl ? `<a class="act-btn" href="${emailUrl}">Send email</a>` : ''}
      </div>
    </div>`;
  }).join('');
}
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.json
    content = data.get("content", "")
    filename = data.get("filename", "requirements.txt")

    # Write to temp file
    with tempfile.NamedTemporaryFile(mode="w", suffix=f"_{filename}", delete=False) as f:
        f.write(content)
        tmp_path = f.name

    try:
        scanner = Scanner()
        packages = scanner.scan(tmp_path)

        lookup = Lookup()
        with ThreadPoolExecutor(max_workers=8) as ex:
            enriched = list(ex.map(lookup.lookup, packages))

        found = [p for p in enriched if p.get("found")]
        return jsonify({"packages": found, "total": len(packages)})

    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@app.route("/compose", methods=["POST"])
def compose():
    packages = request.json.get("packages", [])
    composer = Composer()

    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(composer.compose, packages))

    return jsonify({"results": results})


if __name__ == "__main__":
    print("\n🤫 silent-thanks web app")
    print("   Open: http://localhost:5000\n")
    app.run(debug=False, port=5000)
