"""A translated copy of a crawled page (a language menu's entries) is not crawled again: its link is still probed."""

from accesspath.explore.crawler import _locale_segment, language_variant_of

KNOWN = ["https://t.example/tools/line/orange/status", "https://t.example/en/help", "https://t.example/bus/map"]


def test_a_locale_segment_added_or_changed_is_the_same_page_in_another_language() -> None:
    assert language_variant_of("https://t.example/tools/us-es/line/orange/status", KNOWN) == KNOWN[0]
    assert language_variant_of("https://t.example/tools/us-zh-hans/line/orange/status", KNOWN) == KNOWN[0]
    assert language_variant_of("https://t.example/fr/help", KNOWN) == KNOWN[1]
    assert language_variant_of("https://t.example/pt-br/help", KNOWN) == KNOWN[1]


def test_other_pages_are_not_variants() -> None:
    for url in ["https://t.example/bus/faq", "https://t.example/bus/map/extra", "https://t.example/en/about",
                "https://t.example/train/map", "https://t.example/tools/line/silver/status",
                "https://other.example/fr/help", "https://t.example/fr/help?q=1", "https://t.example/bus/map"]:
        assert language_variant_of(url, KNOWN) is None, url
    assert not any(_locale_segment(s) for s in ["bus", "map", "faq", "help", "news", "line", "status", "tools", "api"])
