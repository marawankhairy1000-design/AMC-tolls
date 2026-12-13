# app.py — Flask 3.x, Python 3.11+
# deploy: vercel --prod  (via @vercel/python runtime)
# local:  pip install -r requirements.txt && python app.py

import os
import re
import time
from urllib.parse import urlparse
from flask import Flask, request, jsonify, render_template, send_from_directory
import requests

app = Flask(__name__, template_folder="templates", static_folder="static")

# ====== RATE LIMIT (in-memory, cukup untuk 1 instance) ======
_rate = {}

def rate_limited(ip: str, limit: int = 20, window: int = 60) -> bool:
    now = time.time()
    entry = _rate.get(ip) or {"count": 0, "reset": now + window}
    if now > entry["reset"]:
        entry = {"count": 0, "reset": now + window}
    entry["count"] += 1
    _rate[ip] = entry
    return entry["count"] > limit

# ====== HOSTNAME → SERVICE ======
HOST_MAP = {
    "linkvertise.com": "linkvertise",
    "linkvertise.net": "linkvertise",
    "loot-labs.com": "lootlabs",
    "lootlabs.gg": "lootlabs",
    "work.ink": "workink",
    "delta-executor.com": "deltakey",
    "hydrogen.lol": "hydrogen",
    "luarmor.net": "luarmor",
    "boost.ink": "boostink",
    "mboost.me": "mboost",
    "rekonise.com": "rekonise",
    "sub2unlock.com": "sub2unlock",
    "sub2unlock.io": "sub2unlock",
    "socialunlock.net": "socialunlock",
    "adf.ly": "adfly",
}

def detect_service(url: str):
    try:
        host = urlparse(url).hostname or ""
    except Exception:
        return None
    host = host.replace("www.", "", 1)
    for domain, svc in HOST_MAP.items():
        if host == domain or host.endswith("." + domain):
            return svc
    return None

# ====== RESOLVERS ======
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"

def resolve_linkvertise(url: str):
    r = requests.post(
        "https://api.sponsor.ajay.app/api/linkvertise/resolve",
        json={"url": url},
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    dest = data.get("destination")
    if not dest:
        raise RuntimeError("NO DESTINATION")
    return {"output": dest}

def resolve_workink(url: str):
    r = requests.get(
        "https://work.ink/api/v1/redirect",
        params={"url": url},
        timeout=20,
        headers={"User-Agent": UA},
    )
    r.raise_for_status()
    data = r.json()
    dest = data.get("url")
    if not dest:
        raise RuntimeError("NO DESTINATION")
    return {"output": dest}

def resolve_delta_key(url: str):
    r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
    r.raise_for_status()
    m = re.search(r'key[:\s"\']+([A-Za-z0-9\-]{8,})', r.text, re.I)
    if not m:
        raise RuntimeError("KEY NOT FOUND")
    return {"output": m.group(1)}

def resolve_adfly(url: str):
    r = requests.get(url, allow_redirects=False, timeout=20, headers={"User-Agent": UA})
    loc = r.headers.get("Location")
    if not loc:
        raise RuntimeError("NO REDIRECT")
    return {"output": loc}

def _stub(service: str):
    def _inner(url: str):
        raise RuntimeError(f"{service.upper()} NEEDS EXTRA INTEGRATION")
    return _inner

RESOLVERS = {
    "linkvertise": resolve_linkvertise,
    "workink": resolve_workink,
    "deltakey": resolve_delta_key,
    "adfly": resolve_adfly,
    "luarmor": resolve_linkvertise,
    "hydrogen": resolve_linkvertise,
    "boostink": resolve_linkvertise,
    "mboost": resolve_linkvertise,
    "rekonise": resolve_linkvertise,
    "lootlabs": _stub("lootlabs"),
    "sub2unlock": _stub("sub2unlock"),
    "socialunlock": _stub("socialunlock"),
}

# ====== ROUTES ======
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/resolve", methods=["POST"])
def api_resolve():
    ip = request.headers.get("x-forwarded-for", request.remote_addr or "0.0.0.0").split(",")[0].strip()
    if rate_limited(ip):
        return jsonify({"status": "error", "message": "RATE LIMIT — WAIT 1 MIN"}), 429

    payload = request.get_json(silent=True) or {}
    code = (payload.get("code") or "").strip()
    if not code:
        return jsonify({"status": "error", "message": "CODE REQUIRED"}), 400

    service = detect_service(code)
    if not service or service not in RESOLVERS:
        return jsonify({"status": "error", "message": "UNSUPPORTED DOMAIN"}), 200

    try:
        result = RESOLVERS[service](code)
        return jsonify({"status": "ok", "output": result["output"]})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e).upper()})

# vercel serverless entry
def handler(request, response):
    return app(request.environ, response.start_response)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=port, debug=False)
