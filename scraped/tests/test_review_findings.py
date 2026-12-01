"""Failing tests for the review, at scraped's level (scraped/tests/test_text_escape.py)."""
import time
import pytest
from scraped.html_markdown import html_to_markdown_str, narrow_text_escape

LIVE = ("<script", "<img", 'href="javascript')  # (the word onerror shown inside a code span is text)


def _md(html, parser):
    return html_to_markdown_str(html, parser=parser, text_escape=narrow_text_escape)


def _shown(md):
    mdit = pytest.importorskip("markdown_it").MarkdownIt("commonmark", {"html": True}).enable("table")
    markdown = pytest.importorskip("markdown")
    return [mdit.render(md), markdown.markdown(md, extensions=["fenced_code", "tables"])]


@pytest.mark.parametrize("parser", ["html.parser", "lxml"])
@pytest.mark.parametrize("html", [
    "<b><pre>&lt;script&gt;alert(1)&lt;/script&gt;</pre></b>",                       # chomp glues ** to the fence
    "<a href='http://a/'><pre>&lt;script&gt;alert(1)&lt;/script&gt;</pre></a>",
    "<p><s><s>x</s></s></p><pre>~~~~\n&lt;script&gt;alert(1)&lt;/script&gt;\n</pre>",  # ~~~~ opens a fence
    "<p><code>a</code><code>`&lt;img src=x onerror=alert(1)&gt;`</code></p>",          # ` + `` = ```
    "<a href=\"http://a/'\" title=\"' ) [z](javascript:alert(1)) '\">t</a>",           # python-markdown reads ' as a title quote
])
def test_markup_the_converter_writes_cannot_free_page_text(html, parser):
    md = _md(html, parser)
    for shown in _shown(md):
        assert not any(p in shown.replace("&lt;", "") for p in LIVE), (md, shown)


@pytest.mark.parametrize("html", [
    "<p>" + "[<br>" * 20000 + "</p>",
    "<div>" + "<div><div><p>x</p></div></div>" * 20000 + "</div>",
    "<ul><li>a</li></ul>text" * 20000,
])
def test_many_siblings_convert_in_linear_time(html):
    t = time.perf_counter()
    _md(html, "lxml")
    assert time.perf_counter() - t < 5
