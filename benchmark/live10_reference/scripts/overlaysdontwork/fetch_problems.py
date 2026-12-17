"""Save problems.json and each problems/<name>.html fragment the page loads (GET, paced)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
os.makedirs(os.path.join(SRC, "problems"), exist_ok=True)
BASE = "https://overlaysdontwork.com/"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context()
    safety.install(ctx)
    safety.pace()
    r = ctx.request.get(BASE + "problems.json")
    print("problems.json", r.status)
    data = r.json()
    with open(os.path.join(SRC, "problems.json"), "w") as f:
        json.dump(data, f, indent=1)
    for name in data["problems"]:
        safety.pace()
        rr = ctx.request.get(BASE + "problems/" + name + ".html")
        print(name, rr.status)
        with open(os.path.join(SRC, "problems", name + ".html"), "w") as f:
            f.write(safety.redact(rr.text()))
    for extra in ["style.min.css"]:
        safety.pace()
        rr = ctx.request.get(BASE + extra)
        with open(os.path.join(SRC, extra), "w") as f:
            f.write(rr.text())
    b.close()
