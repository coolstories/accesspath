"""Live-site mode: testing real websites the operator does not run, without the site ever recording anything the
person did.

The line held: a submission the person triggers (a request sent right after a click or Enter/Space: a booking, a
sign-up, a message, an order) is never sent; it is aborted and recorded as the task's outcome, so the mouse and keyboard
users' outcomes can still be compared. Nothing the agent typed leaves in a write except as a search query; URLs
carrying contact details, private-network addresses, deny-listed links (logout, delete) and leaving the site are
refused. Everything else a page does by itself goes through, so the site behaves as it does for a visitor: third-party
resources, analytics and bot checks, consent records, search APIs that use POST, GraphQL queries, WebSockets (a socket
message carrying typed text is dropped). robots.txt governs the automated crawl, not a task performed as a person
would."""

from __future__ import annotations

import re

import pytest

from accesspath.browser.session import GuardLog, live_decision, site_of
from accesspath.config import DEFAULT_CRAWL_DENY, Settings, get_settings, set_settings
from accesspath.models import AgentMode, CompletionCondition, MouseClick, PressKey, TaskDefinition, TaskStep, TypeText

T = {"https://www.example.org:443"}


def d(url: str, method: str = "GET", rtype: str = "script", *, nav: bool = False, ro: bool = False, armed: bool = True,
      body: str | None = None, typed: list[str] | None = None):
    return live_decision(url, method, rtype, main_navigation=nav, targets=T, read_only=ro, armed=armed,
                         deny=re.compile(DEFAULT_CRAWL_DENY), body=body, typed=typed or [])


def test_site_of_groups_subdomains_and_country_code_second_levels() -> None:
    assert site_of("www.example.org") == "example.org" == site_of("search.example.org")
    assert site_of("shop.example.co.uk") == "example.co.uk"
    assert site_of("www.gov.uk") == "www.gov.uk"  # the suffix itself is never taken as the site
    assert site_of("127.0.0.1") == "127.0.0.1"


def test_third_party_resources_load_but_leaving_the_site_does_not() -> None:
    assert d("https://cdn.jsdelivr.net/npm/x.js")[0] == "continue"
    assert d("https://fonts.gstatic.com/a.woff2", rtype="font")[0] == "continue"
    assert d("https://search.example.org/results?q=library", rtype="document", nav=True)[0] == "continue"
    assert d("https://www.other.com/", rtype="document", nav=True) == ("abort", "off-site navigation")
    # A third-party frame (a map, a video) is a resource of the page, not the person leaving it.
    assert d("https://www.youtube.com/embed/abc", rtype="document", nav=False)[0] == "continue"


def test_what_the_person_submits_never_leaves_and_is_the_outcome() -> None:
    # Right after a click or Enter: a form post or fetch is the person's submission, intercepted (never sent).
    assert d("https://www.example.org/contact", "POST", "document") == ("intercept", "submission (not sent)")
    assert d("https://api.example.org/v1/bookings", "POST", "fetch")[0] == "intercept"
    assert d("https://forms.example-forms.com/f/abc", "POST", "document")[0] == "intercept"
    # A third-party script call right after a click is never sent either. It is the task's outcome only when it carries
    # what the person typed (a booking widget's form); without that (the ad-tech burst a consent click sets off) it is
    # held but not counted as the person's submission (live1, BBC: a consent click was taken for a task).
    assert d("https://booking.widgetco.io/api/reserve", "POST", "fetch", body='{"slot": "10:30"}')[0] == "abort"
    assert d("https://booking.widgetco.io/api/reserve", "POST", "fetch", body='{"name": "jordan sample"}',
             typed=["jordan sample"])[0] == "intercept"
    assert d("https://elb.the-ozone-project.com/openrtb2/auction", "POST", "fetch", body='{"imp": [1]}') == \
        ("abort", "third-party write after an activation (held; not the task's outcome)")
    assert d("https://forms.example-forms.com/f/abc", "POST", "fetch")[0] == "abort"
    assert d("https://www.example.org/x", "DELETE", "fetch")[0] == "intercept"
    # The crawler's clicks are activations too: in its read-only contexts the write is held, not an outcome.
    assert d("https://www.example.org/contact", "POST", "document", ro=True)[0] == "abort"


def test_typed_data_leaves_only_as_a_search() -> None:
    typed = ["sam example", "harbour gate"]
    # Not right after an activation, but carrying what was typed (an autosave, a chat message): held.
    assert d("https://www.example.org/draft", "POST", "fetch", armed=False, body='{"name": "Sam Example"}',
             typed=typed) == ("abort", "write carrying typed data")
    assert d("https://www.example.org/draft", "POST", "fetch", armed=False, body="note=x&email=sam%40example.org",
             typed=["sam@example.org"])[1] == "write carrying typed data"
    # An opaque blob that merely looks like it holds an address (a bot sensor) is not typed data.
    assert d("https://www.example.org/x9/sensor", "POST", "xhr", armed=False, body="d=ab@cd.ef;gh")[0] == "continue"
    # A search API that takes POST, or a GraphQL query, is a read: it goes through even right after Enter.
    algolia = '{"requests": [{"indexName": "parks", "params": "query=harbour%20gate&hitsPerPage=20"}]}'
    assert d("https://abc-dsn.algolia.net/1/indexes/*/queries", "POST", "xhr", body=algolia, typed=typed)[0] == "continue"
    gql = '{"operationName": "Search", "query": "query Search($q: String) { parks(q: $q) { name } }", "variables": {"q": "harbour gate"}}'
    assert d("https://www.example.org/graphql", "POST", "fetch", body=gql, typed=typed)[0] == "continue"
    assert d("https://www.example.org/search", "POST", "fetch", body="q=harbour+gate&page=2", typed=typed)[0] == "continue"
    # A GraphQL mutation is not a read.
    mut = '{"query": "mutation Book($d: String) { book(date: $d) { id } }", "variables": {"d": "2027-01-10"}}'
    assert d("https://www.example.org/graphql", "POST", "fetch", body=mut)[0] == "intercept"


def test_the_pages_own_background_traffic_goes_through() -> None:
    # Analytics, monitoring, bot checks, consent records: sent as for any visitor (nothing the person typed in them).
    assert d("https://www.google-analytics.com/g/collect?v=2", "POST", "ping", armed=False)[0] == "continue"
    assert d("https://www.example.org/cdn-cgi/challenge-platform/h/b/fo/1", "POST", "xhr", armed=False)[0] == "continue"
    assert d("https://jnn-pa.googleapis.com/$rpc/x", "POST", "fetch", armed=False)[0] == "continue"
    # Telemetry sent right after a click is still telemetry, not the person's submission.
    assert d("https://www.example.org/api/collect", "POST", "fetch")[0] == "continue"
    assert d("https://www.example.org/events", "POST", "xhr")[0] == "continue"
    # But telemetry carrying what was typed is held.
    assert d("https://www.example.org/events", "POST", "xhr", body='{"field": "sam example"}', typed=["sam example"])[0] == "abort"


def test_contact_details_private_addresses_and_deny_listed_links_are_refused() -> None:
    # A sign-up sent as a GET (a JSONP subscribe) carries an email: never sent.
    assert d("https://list.example.com/subscribe/post-json?u=1&EMAIL=a%40b.example")[1] == "contact details in URL"
    assert d("https://www.example.org/s?phone=0123", "GET", "xhr")[1] == "contact details in URL"
    assert d("https://www.example.org/search?q=opening+hours", "GET", "document", nav=True)[0] == "continue"
    assert d("http://192.168.1.10/admin")[1] == "private network"
    assert d("http://localhost:8080/x")[1] == "private network"
    assert d("http://169.254.169.254/latest/meta-data")[1] == "forbidden address"
    assert d("https://www.example.org/account/logout", "GET", "document", nav=True)[1] == "deny-listed path"
    assert d("ftp://www.example.org/x")[0] == "abort"


def test_only_clicks_and_enter_or_space_arm_a_submission() -> None:
    log = GuardLog()
    assert not log.armed()
    log.mark_input(TypeText(text="hello"))
    assert not log.armed() and log.typed == ["hello"]
    log.mark_input(TypeText(text="ab"))  # too short to recognise in a request
    assert log.typed == ["hello"]
    log.mark_input(PressKey(key="Tab"))
    assert not log.armed()
    log.mark_input(PressKey(key="Enter"))
    assert log.armed()
    log2 = GuardLog()
    log2.mark_input(MouseClick(x=1, y=1))
    assert log2.armed()


@pytest.mark.browser
async def test_live_mode_intercepts_the_submission_and_the_site_never_receives_it(bench_server, browser_manager) -> None:
    import httpx

    from accesspath.orchestrator import new_run_id, run_agent

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        url = get_settings().bench_origin + "/sites/t6-shown/badge-preview"
        task = TaskDefinition(id="live-badge", title="t", objective="order a badge", start_url=url,
                              steps=[TaskStep(action="fill", target="Name on badge", value="Sam Example"),
                                     TaskStep(action="activate", target="Order badge")],
                              allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                              max_duration_s=60)
        run_id = new_run_id()
        for mode in (AgentMode.STANDARD, AgentMode.KEYBOARD):
            tr = await run_agent(task, mode, run_id=run_id, artifacts_dir=None, cancel=__import__(
                "accesspath.browser.executor", fromlist=["CancelToken"]).CancelToken(), screenshots="none", axe=False)
            assert tr.status.value == "completed", (mode, tr.status_reason, tr.blocked_requests)
            sub = tr.submissions[-1]
            assert sub["intercepted"] is True and sub["path"] == "/sites/api/submit"
            assert sub["body"]["fields"] == {"name": "Sam Example"}
            # The application never received it.
            state = httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run_id}-{mode.value}").json()
            assert state["submissions"] == []
            assert any(b.startswith("submission (not sent):POST") for b in tr.blocked_requests)
    finally:
        set_settings(old)


def test_bot_protection_interstitials_are_recognised_and_ordinary_pages_are_not() -> None:
    from accesspath.browser.botwall import bot_challenge

    assert bot_challenge("Just a moment...", "Checking if the site connection is secure", 403)
    assert bot_challenge("Access Denied", "You don't have permission to access \"http://x/\" on this server. Reference #18.1a2b3c")
    assert bot_challenge("", "Request unsuccessful. Incapsula incident ID: 123")
    assert bot_challenge("Human Verification", "Please verify you are a human to continue.")
    assert bot_challenge("example.org", "Performance & security by Cloudflare\nCloudflare Ray ID: 8a1", 403)
    # A real page that mentions these words, or has a CAPTCHA in a form, is not an interstitial.
    article = "How Cloudflare Ray ID works. " + "Long article text. " * 200
    assert bot_challenge("Blog: Just a moment of your time", article) is None
    assert bot_challenge("Contact us", "Name\nEmail\nMessage\nI'm not a robot\nSend", 200) is None


@pytest.mark.browser
async def test_a_run_that_ends_on_a_bot_interstitial_is_an_app_failure_never_a_barrier(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.orchestrator import new_run_id, run_differential

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        url = get_settings().bench_origin + "/sites/t7-live/challenge"
        task = TaskDefinition(id="live-wall", title="t", objective="get past", start_url=url,
                              steps=[TaskStep(action="activate", target="Verify")], allowed_path_prefix="/sites/",
                              completion=CompletionCondition(submission=True), max_duration_s=40)
        rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
        assert rep.verdict == "app_failure", (rep.verdict, rep.verdict_reason)
        assert "bot protection" in rep.verdict_reason
    finally:
        set_settings(old)
