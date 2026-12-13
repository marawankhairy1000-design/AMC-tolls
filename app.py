import os
from flask import Flask, request, jsonify, render_template
import requests
import re
from urllib.parse import urlparse
import time

app = Flask(__name__, template_folder="templates")

# ... (semua fungsi rate_limited, detect_service, resolvers tetap sama) ...

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/resolve", methods=["POST"])
def api_resolve():
    # ... (logic persis sama) ...
    pass

# Vercel @vercel/python cari `app` secara default, tapi kalau di-wrap dalam `handler`
# mereka kadang bingung. Flask app udah WSGI-compliant, jadi biasanya cukup.
# Kalau 500 tetap muncul, buang custom handler dan biarkan `app` ekspos.

if __name__ == "__main__":
    app.run(port=3000)
