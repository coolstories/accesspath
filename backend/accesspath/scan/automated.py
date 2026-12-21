"""Automated WCAG checks (axe-core) of an exploration, kept apart from the agents' results.

The mouse agent already runs axe-core on each state of every task run (orchestrator, evaluator `run_axe`) and the
results are stored with the run (report.standard.axe_states). This module only reads them back and groups them for
the report: WCAG rules only (axe's best-practice rules are left out), each affected element once (the same element on
several pages is one element with several pages), with the WCAG success criteria from axe's own tags and a short fix.

These are rule-based detections, not behaviour the agents observed: nothing here is verified by the keyboard and mouse
comparison, and axe-core checks only what can be decided from the page's code (it cannot judge, for example, whether a
text alternative is accurate). The pages covered are the states where tasks ran, not every page the crawl found.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

IMPACT_ORDER = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
MAX_ELEMENTS = 25  # per rule in the response; the count is of all of them

CRITERIA = {
    "1.1.1": "Non-text Content", "1.2.2": "Captions (Prerecorded)", "1.3.1": "Info and Relationships",
    "1.3.5": "Identify Input Purpose", "1.4.1": "Use of Color", "1.4.3": "Contrast (Minimum)", "1.4.4": "Resize Text",
    "1.4.12": "Text Spacing", "2.1.1": "Keyboard", "2.2.1": "Timing Adjustable", "2.2.2": "Pause, Stop, Hide",
    "2.4.1": "Bypass Blocks", "2.4.2": "Page Titled", "2.4.4": "Link Purpose (In Context)", "2.5.3": "Label in Name",
    "2.5.8": "Target Size (Minimum)", "3.1.1": "Language of Page", "3.1.2": "Language of Parts",
    "3.3.2": "Labels or Instructions", "4.1.1": "Parsing", "4.1.2": "Name, Role, Value",
}

FIXES = {
    "color-contrast": "Raise the contrast between the text and its background to at least 4.5:1 (3:1 for large text).",
    "image-alt": "Give each image an alt attribute: a short description of what it shows or does, or alt=\"\" if it is "
                 "only decoration.",
    "input-image-alt": "Give the image button an alt attribute that says what the button does.",
    "role-img-alt": "Give the element with role=\"img\" an accessible name (aria-label or aria-labelledby).",
    "svg-img-alt": "Give the SVG with role=\"img\" an accessible name (a <title> or aria-label).",
    "area-alt": "Give each image-map area an alt attribute that describes its link.",
    "object-alt": "Give the <object> element a text alternative.",
    "link-name": "Give each link text a screen reader can read: visible text, or aria-label on an icon-only link.",
    "button-name": "Give each button an accessible name: visible text, or aria-label on an icon-only button.",
    "input-button-name": "Give the input button a value or aria-label that says what it does.",
    "label": "Associate a visible <label> with each form field (for/id), or give the field an aria-label.",
    "select-name": "Associate a visible <label> with the dropdown, or give it an aria-label.",
    "aria-input-field-name": "Give the custom input an accessible name (aria-label or aria-labelledby).",
    "aria-toggle-field-name": "Give the custom checkbox, switch or radio an accessible name.",
    "aria-command-name": "Give the custom button, link or menu item an accessible name.",
    "aria-progressbar-name": "Give the progress bar an accessible name.",
    "html-has-lang": "Add a lang attribute to the <html> element (for example lang=\"en\").",
    "html-lang-valid": "Use a valid language code in the <html> lang attribute.",
    "valid-lang": "Use a valid language code in each lang attribute.",
    "document-title": "Give the page a descriptive <title>.",
    "frame-title": "Give each <iframe> a title attribute that describes its content.",
    "link-in-text-block": "Make links in body text distinguishable without color alone (underline them, or a 3:1 "
                          "contrast with the text and a non-color cue on focus and hover).",
    "list": "Put only <li>, <script> or <template> elements directly inside <ul> and <ol>.",
    "listitem": "Place each <li> inside a <ul> or <ol>.",
    "definition-list": "Put only <dt>/<dd> groups directly inside <dl>.",
    "dlitem": "Place each <dt> and <dd> inside a <dl>.",
    "aria-required-attr": "Add the ARIA attributes that the element's role requires.",
    "aria-valid-attr": "Correct misspelled or unknown aria-* attributes.",
    "aria-valid-attr-value": "Give each aria-* attribute a valid value (for example an id that exists).",
    "aria-allowed-attr": "Remove ARIA attributes that the element's role does not allow.",
    "aria-roles": "Use valid ARIA role values.",
    "aria-required-children": "Give the ARIA role the child roles it requires (for example a list of options).",
    "aria-required-parent": "Place the element inside the parent role it requires.",
    "aria-hidden-focus": "Remove focusable elements from inside aria-hidden=\"true\", or make them not focusable.",
    "aria-hidden-body": "Remove aria-hidden from the <body> element.",
    "nested-interactive": "Do not put focusable controls inside another interactive control.",
    "scrollable-region-focusable": "Make the scrollable region focusable (tabindex=\"0\") so it can be scrolled with "
                                   "the keyboard.",
    "frame-focusable-content": "Do not give a frame with focusable content tabindex=\"-1\".",
    "meta-viewport": "Allow zooming: remove user-scalable=no and maximum-scale below 2 from the viewport meta tag.",
    "autocomplete-valid": "Use valid autocomplete values on personal-data fields.",
    "td-headers-attr": "Make each headers attribute point to header cells in the same table.",
    "th-has-data-cells": "Make each table header describe data cells.",
    "video-caption": "Provide captions for the video.",
    "bypass": "Provide a way to skip repeated content (a skip link, landmarks or headings).",
    "target-size": "Make touch targets at least 24 by 24 CSS pixels, or space them apart.",
    "duplicate-id-aria": "Make ids referenced by ARIA attributes unique.",
}


def _criteria(tags: list[str]) -> list[dict[str, str]]:
    out = []
    for t in tags:
        m = re.fullmatch(r"wcag(\d)(\d)(\d{1,2})", t)
        if m:
            sc = f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
            slug = _slug(sc)
            out.append({"id": sc, "name": CRITERIA.get(sc, ""),
                        "url": f"https://www.w3.org/WAI/WCAG22/Understanding/{slug}" if slug else ""})
    return out


def _slug(sc: str) -> str:
    name = CRITERIA.get(sc)
    if not name:
        return ""
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("(", "").replace(")", "")).strip("-")


def _level(tags: list[str]) -> str:
    if any(re.fullmatch(r"wcag2\d?aaa", t) for t in tags):
        return "AAA"
    if any(re.fullmatch(r"wcag2\d?aa", t) for t in tags):
        return "AA"
    if any(re.fullmatch(r"wcag2\d?a", t) for t in tags):
        return "A"
    return ""


def _page(url: str) -> str | None:
    try:
        u = urlsplit(url or "")
    except ValueError:
        return None
    if u.scheme not in ("http", "https"):
        return None
    return f"{u.scheme}://{u.netloc}{u.path or '/'}"


def summarize(runs: list[list[dict[str, Any]]]) -> dict[str, Any]:
    """Group the axe results of every run of an exploration: one entry per WCAG rule, each element once."""
    pages: set[str] = set()
    rules: dict[str, dict[str, Any]] = {}
    other_rules: set[str] = set()
    states = 0
    for run in runs:
        for st in run:
            page = _page(str(st.get("url") or ""))
            if page is None or st.get("error"):
                continue
            states += 1
            pages.add(page)
            for v in st.get("violations") or []:
                if not isinstance(v, dict) or not v.get("id"):
                    continue
                tags = [str(t) for t in v.get("tags") or []]
                level = _level(tags)
                if not level:
                    other_rules.add(str(v["id"]))  # axe best practice, not a WCAG requirement: not reported here
                    continue
                r = rules.setdefault(str(v["id"]), {
                    "rule": str(v["id"]), "impact": v.get("impact") or "", "help": v.get("help") or "",
                    "help_url": v.get("helpUrl") or "", "level": level, "criteria": _criteria(tags),
                    "fix": FIXES.get(str(v["id"]), ""), "elements": {},
                })
                for n in v.get("nodes") or []:
                    target = n.get("target") or []
                    sel = " ".join(str(x) for x in target) if isinstance(target, list) else str(target)
                    key = (sel, str(n.get("html") or "")[:200])
                    el = r["elements"].setdefault(key, {"selector": sel, "html": str(n.get("html") or "")[:300], "pages": []})
                    if page not in el["pages"]:
                        el["pages"].append(page)
    out_rules = []
    for r in rules.values():
        els = list(r.pop("elements").values())
        r["element_count"] = len(els)
        r["pages"] = sorted({p for e in els for p in e["pages"]})
        r["elements"] = els[:MAX_ELEMENTS]
        out_rules.append(r)
    out_rules.sort(key=lambda r: (IMPACT_ORDER.get(r["impact"], 9), -r["element_count"], r["rule"]))
    return {
        "available": states > 0,
        "tool": "axe-core",
        "pages_checked": sorted(pages),
        "states_checked": states,
        "rules": out_rules,
        "rule_count": len(out_rules),
        "element_count": sum(r["element_count"] for r in out_rules),
        "best_practice_rules_omitted": sorted(other_rules),
    }
