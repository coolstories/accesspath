"""Bot-protection interstitials on live sites (Cloudflare, Akamai, Imperva, PerimeterX, DataDome, ...).

A page that a bot-protection service puts in front of the site ("Just a moment...", "Access Denied", "Verify you are
human") is not the site: a run that ends on one says nothing about accessibility. Such a run is recorded as an
application failure tagged "bot protection" (never a barrier), and the live-site report counts it apart from
accessibility results. The challenge is never solved or bypassed.

Only whole-page interstitials count: a CAPTCHA widget inside an otherwise normal form is part of the page."""

from __future__ import annotations

import re

_TITLE = re.compile(r"(?i)^\s*(just a moment|attention required|access denied|pardon our interruption|"
                    r"are you a (robot|human)|verify(ing)? (you are|you're) (a )?human|security check|"
                    r"request (unsuccessful|blocked)|checking your browser|ddos protection|bot (check|verification)|"
                    r"one more step|please wait\.{0,3}$|403 forbidden|blocked|human verification|are you human)")
_TEXT = re.compile(r"(?i)(checking (if the site connection is secure|your browser before accessing)|"
                   r"enable javascript and cookies to continue|verify you are human by completing|"
                   r"performance (&|and) security by cloudflare|cloudflare ray id|"
                   r"you don't have permission to access .{0,80} on this server|reference ?#\d+\.[0-9a-f]+|"
                   r"incapsula incident id|request unsuccessful\. incapsula|px-captcha|press (&|and) hold to confirm|"
                   r"datadome|why have i been blocked|your (request|access) (has been|was) blocked|"
                   r"automated (access|requests|queries) .{0,40}(detected|blocked|not allowed)|"
                   r"make sure you'?re not a robot|type the characters you see)")


def bot_challenge(title: str | None, text: str | None, status: int | None = None) -> str | None:
    """The marker that identifies a bot-protection interstitial, or None. The page must be short (an interstitial,
    not an article that mentions Cloudflare) or the HTTP status must be a refusal (403, 429, 503)."""
    t = (title or "").strip()
    body = (text or "").strip()
    short = len(body) < 1500
    refused = status in (403, 429, 503)
    m = _TITLE.search(t)
    if m and (short or refused):
        return f"title '{t[:60]}'"
    m = _TEXT.search(body[:6000])
    if m and (short or refused):
        return f"text '{m.group(0)[:60]}'"
    return None


__all__ = ["bot_challenge"]
