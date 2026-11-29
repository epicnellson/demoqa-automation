"""Local test dashboard for the DemoQA Selenium framework.

Runs pytest subsets from a clickable web page instead of typing commands.
Standard library only (no Flask, no extra installs).

    .\\.venv\\Scripts\\python.exe run_dashboard.py

Then open http://127.0.0.1:8765 (it opens automatically).

The server binds to 127.0.0.1 only, never uses a shell, and only accepts
preset groups from the whitelist below, so nothing arbitrary is executed.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE = Path(__file__).resolve().parent
REPORT = BASE / "reports" / "report.html"

# preset id -> pytest arguments (paths, -m, -k). Never built from user text.
PRESETS = {
    "all": [],
    "elements": ["tests/test_elements_basic.py", "tests/test_web_tables.py"],
    "forms": ["tests/test_practice_form.py"],
    "widgets": ["tests/test_widgets.py"],
    "negative": ["-m", "negative"],
    "data_driven": ["-m", "data_driven"],
    "text_box": ["-k", "text_box"],
    "check_box": ["-k", "check_box"],
    "radio": ["-k", "radio"],
    "web_tables": ["-k", "web_tables"],
    "practice_form": ["-k", "practice_form"],
    "tabs": ["-k", "tabs"],
    "accordian": ["-k", "accordian"],
    "progress_bar": ["-k", "progress_bar"],
    "slider": ["-k", "slider"],
}

NODEID_RE = re.compile(r"^tests/[A-Za-z0-9_./\[\]:\-]+$")
BROWSERS = {"chrome", "firefox", "edge"}

LOCK = threading.Lock()
STATE = {
    "running": False,
    "lines": [],
    "returncode": None,
    "label": "",
    "started": None,
    "finished": None,
    "proc": None,
}


def _reader(proc, label):
    try:
        for line in proc.stdout:
            with LOCK:
                STATE["lines"].append(line.rstrip("\r\n"))
    finally:
        proc.wait()
        with LOCK:
            STATE["running"] = False
            STATE["returncode"] = proc.returncode
            STATE["finished"] = time.time()
            STATE["proc"] = None


def start_run(args, label):
    with LOCK:
        if STATE["running"]:
            return False, "a run is already in progress"
        STATE["running"] = True
        STATE["lines"] = []
        STATE["returncode"] = None
        STATE["label"] = label
        STATE["started"] = time.time()
        STATE["finished"] = None

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    cmd = [sys.executable, "-m", "pytest", *args, "-v"]
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
    except Exception as exc:  # pragma: no cover - defensive
        with LOCK:
            STATE["running"] = False
            STATE["lines"].append(f"Failed to start pytest: {exc}")
            STATE["returncode"] = -1
        return False, str(exc)

    with LOCK:
        STATE["proc"] = proc
    threading.Thread(target=_reader, args=(proc, label), daemon=True).start()
    return True, "started"


def stop_run():
    with LOCK:
        proc = STATE["proc"]
    if proc and proc.poll() is None:
        proc.terminate()
        return True
    return False


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DemoQA Test Dashboard</title>
<style>
  :root { --bg:#0f172a; --card:#1e293b; --line:#334155; --text:#e2e8f0;
          --muted:#94a3b8; --accent:#38bdf8; --ok:#22c55e; --bad:#ef4444; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: "Segoe UI", system-ui, sans-serif; background:var(--bg); color:var(--text); }
  header { padding:18px 24px; border-bottom:1px solid var(--line); display:flex; align-items:center; gap:16px; flex-wrap:wrap; }
  h1 { font-size:18px; margin:0; font-weight:600; }
  .badge { padding:3px 10px; border-radius:999px; font-size:12px; background:#334155; color:var(--muted); }
  .badge.run { background:#0c4a6e; color:var(--accent); }
  .badge.ok { background:#14532d; color:#86efac; }
  .badge.bad { background:#7f1d1d; color:#fca5a5; }
  main { padding:20px 24px; max-width:1100px; margin:0 auto; }
  .panel { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px; margin-bottom:18px; }
  .panel h2 { font-size:13px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin:0 0 12px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px,1fr)); gap:10px; }
  button { background:#0b1220; color:var(--text); border:1px solid var(--line); border-radius:9px;
           padding:11px 12px; font-size:13px; cursor:pointer; text-align:left; transition:.15s; }
  button:hover:not(:disabled) { border-color:var(--accent); color:var(--accent); }
  button:disabled { opacity:.4; cursor:not-allowed; }
  button.primary { border-color:var(--accent); color:var(--accent); font-weight:600; }
  .opts { display:flex; gap:22px; flex-wrap:wrap; align-items:center; font-size:13px; color:var(--muted); }
  .opts label { display:flex; align-items:center; gap:7px; cursor:pointer; }
  select, input[type=text] { background:#0b1220; color:var(--text); border:1px solid var(--line);
                             border-radius:8px; padding:8px 10px; font-size:13px; }
  input[type=text] { flex:1; min-width:220px; }
  .row { display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
  pre { background:#0b1220; border:1px solid var(--line); border-radius:10px; padding:14px;
        height:360px; overflow:auto; font-family:Consolas,"Cascadia Mono",monospace; font-size:12.5px;
        line-height:1.5; margin:0; white-space:pre-wrap; word-break:break-word; }
  a { color:var(--accent); }
  .hint { font-size:12px; color:var(--muted); margin-top:8px; }
</style>
</head>
<body>
<header>
  <h1>DemoQA Test Dashboard</h1>
  <span id="status" class="badge">idle</span>
  <span id="label" class="badge"></span>
  <span style="flex:1"></span>
  <a id="report" href="/report" target="_blank">Open last report &#8599;</a>
</header>
<main>
  <div class="panel">
    <h2>Run</h2>
    <div class="opts" style="margin-bottom:14px">
      <label><input type="checkbox" id="shots"> Screenshot every test (--screenshots)</label>
      <label><input type="checkbox" id="headless"> Headless (--headless)</label>
      <label>Browser
        <select id="browser">
          <option value="chrome">Chrome</option>
          <option value="firefox">Firefox</option>
          <option value="edge">Edge</option>
        </select>
      </label>
    </div>
    <div class="grid" id="presets"></div>
    <div class="hint">"All tests" takes about 11 minutes. Single groups are much faster.</div>
  </div>

  <div class="panel">
    <h2>One test</h2>
    <div class="row">
      <input type="text" id="nodeid" placeholder="tests/test_practice_form.py::test_practice_form_invalid_email">
      <button id="runNode">Run node id</button>
      <button id="stop" disabled>Stop</button>
    </div>
    <div class="hint">Paste a node id from the report or from <code>pytest --collect-only -q</code>.</div>
  </div>

  <div class="panel">
    <h2>Output</h2>
    <pre id="out">Ready. Pick a group above.</pre>
  </div>
</main>
<script>
const PRESETS = __PRESETS__;
const out = document.getElementById('out');
const statusEl = document.getElementById('status');
const labelEl = document.getElementById('label');
const stopBtn = document.getElementById('stop');
let offset = 0;

function presetButtons() {
  const box = document.getElementById('presets');
  PRESETS.forEach(([id, name]) => {
    const b = document.createElement('button');
    b.textContent = name;
    if (id === 'all') b.className = 'primary';
    b.onclick = () => runPreset(id);
    box.appendChild(b);
  });
}
presetButtons();

function opts() {
  return {
    screenshots: document.getElementById('shots').checked,
    headless: document.getElementById('headless').checked,
    browser: document.getElementById('browser').value,
  };
}

function setBusy(busy) {
  document.querySelectorAll('#presets button, #runNode, #stop').forEach(el => {
    if (el.id === 'stop') { el.disabled = !busy; return; }
    el.disabled = busy;
  });
}

async function post(path, body) {
  const r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'},
                              body: JSON.stringify(body)});
  return r.json();
}

async function runPreset(id) {
  offset = 0; out.textContent = '';
  const res = await post('/run', Object.assign({preset:id}, opts()));
  if (!res.ok) { out.textContent = res.error || 'failed to start'; return; }
  setBusy(true); poll();
}

async function runNode() {
  offset = 0; out.textContent = '';
  const nodeid = document.getElementById('nodeid').value.trim();
  const res = await post('/run', Object.assign({nodeid}, opts()));
  if (!res.ok) { out.textContent = res.error || 'failed to start'; return; }
  setBusy(true); poll();
}

document.getElementById('runNode').onclick = runNode;
document.getElementById('nodeid').addEventListener('keydown', e => {
  if (e.key === 'Enter') runNode();
});
stopBtn.onclick = async () => { await post('/stop', {}); };

async function poll() {
  const r = await fetch('/state?offset=' + offset);
  const s = await r.json();
  if (s.lines.length) {
    out.textContent += s.lines.join('\\n') + '\\n';
    offset = s.next;
    out.scrollTop = out.scrollHeight;
  }
  labelEl.textContent = s.label || '';
  if (s.running) {
    statusEl.textContent = 'running';
    statusEl.className = 'badge run';
    setTimeout(poll, 700);
  } else {
    setBusy(false);
    if (s.returncode === 0) { statusEl.textContent = 'passed'; statusEl.className = 'badge ok'; }
    else if (s.returncode === null) { statusEl.textContent = 'idle'; statusEl.className = 'badge'; }
    else { statusEl.textContent = 'finished (exit ' + s.returncode + ')'; statusEl.className = 'badge bad'; }
  }
}

// Pick up a run that was already started (e.g. page refresh).
(async () => {
  const s = await (await fetch('/state?offset=0')).json();
  if (s.running || s.returncode !== null) { offset = 0; setBusy(s.running); poll(); }
})();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "DemoQADashboard/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            presets = [
                ["all", "All tests"],
                ["elements", "Elements (all)"],
                ["forms", "Forms (all)"],
                ["widgets", "Widgets (all)"],
                ["negative", "Negative / edge"],
                ["data_driven", "Data-driven"],
                ["text_box", "Text Box"],
                ["check_box", "Check Box"],
                ["radio", "Radio Button"],
                ["web_tables", "Web Tables"],
                ["practice_form", "Practice Form"],
                ["tabs", "Tabs"],
                ["accordian", "Accordian"],
                ["progress_bar", "Progress Bar"],
                ["slider", "Slider"],
            ]
            html = PAGE.replace("__PRESETS__", json.dumps(presets))
            return self._send(200, html, "text/html; charset=utf-8")
        if path == "/state":
            q = parse_qs(urlparse(self.path).query)
            try:
                offset = int(q.get("offset", ["0"])[0])
            except ValueError:
                offset = 0
            with LOCK:
                lines = STATE["lines"][offset:]
                payload = {
                    "running": STATE["running"],
                    "lines": lines,
                    "next": offset + len(lines),
                    "returncode": STATE["returncode"],
                    "label": STATE["label"],
                }
            return self._send(200, json.dumps(payload))
        if path == "/report":
            if REPORT.exists():
                return self._send(200, REPORT.read_bytes(), "text/html; charset=utf-8")
            return self._send(404, "<h1>No report yet. Run some tests first.</h1>",
                              "text/html; charset=utf-8")
        if path == "/favicon.ico":
            return self._send(204, b"")
        return self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0) or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, json.dumps({"ok": False, "error": "bad json"}))

        if path == "/stop":
            return self._send(200, json.dumps({"ok": stop_run()}))

        if path != "/run":
            return self._send(404, json.dumps({"ok": False, "error": "not found"}))

        args = []
        preset = body.get("preset")
        nodeid = (body.get("nodeid") or "").strip()
        if preset is not None:
            if preset not in PRESETS:
                return self._send(400, json.dumps({"ok": False, "error": "unknown preset"}))
            args.extend(PRESETS[preset])
            label = preset
        elif nodeid:
            if not NODEID_RE.match(nodeid):
                return self._send(400, json.dumps(
                    {"ok": False, "error": "node id must look like tests/file.py::test_name"}))
            args.append(nodeid)
            label = nodeid
        else:
            return self._send(400, json.dumps({"ok": False, "error": "nothing selected"}))

        browser = body.get("browser", "chrome")
        if browser not in BROWSERS:
            return self._send(400, json.dumps({"ok": False, "error": "bad browser"}))
        if body.get("screenshots"):
            args.append("--screenshots")
        if body.get("headless"):
            args.append("--headless")
        args.extend(["--browser", browser])

        ok, msg = start_run(args, label)
        return self._send(200 if ok else 409, json.dumps({"ok": ok, "error": None if ok else msg}))


def main():
    parser = argparse.ArgumentParser(description="DemoQA test dashboard")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    opts = parser.parse_args()

    port = opts.port
    for _ in range(10):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            port += 1
    else:
        print("Could not find a free port.")
        return 1

    url = f"http://127.0.0.1:{port}/"
    print(f"DemoQA dashboard running at {url}")
    print("Press Ctrl+C to stop.")
    if not opts.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
