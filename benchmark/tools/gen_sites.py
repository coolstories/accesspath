"""One-off generator for benchmark site HTML (shared shell + per-page body). Output is committed as static files."""
import sys
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title} (synthetic test site)</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<script src="/sites/_shared/bench.js"></script>
<script src="/sites/_shared/widgets.js"></script>
</head>
<body>
<header class="site-header">
  <span class="brand">{brand}</span>
  <nav aria-label="Main">{nav}</nav>
</header>
<main>
{body}
</main>
<footer class="site-footer"><a href="#privacy">Privacy</a><a href="#accessibility">Accessibility statement</a><a href="#help">Help</a></footer>
<script>
{script}
</script>
</body>
</html>
"""


def nav(*items):
    return "".join(f'<a href="#{i.lower().replace(" ", "-")}">{i}</a>' for i in items)


def write(scenario, variant, title, brand, navitems, body, script):
    d = SITES / scenario
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{variant}.html").write_text(SHELL.format(title=title, brand=brand, nav=nav(*navitems), body=body.strip("\n"), script=script.strip("\n")))


PAGES = {}


def page(scenario, variant):
    def deco(fn):
        PAGES[(scenario, variant)] = fn
        return fn
    return deco


def run(module_pages):
    for (scenario, variant), fn in module_pages.items():
        write(scenario, variant, *fn())
        print("wrote", scenario, variant)
