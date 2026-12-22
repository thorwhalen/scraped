"""Light HTML -> Markdown conversion: one document in, one Markdown string out.

This module imports only ``bs4`` and ``markdownify``, never ``scrapy`` or
``hubcap``, so a caller that only needs the converter (e.g. ``contaix``) can use
it without paying for the crawler stack::

    >>> from scraped.html_markdown import html_to_markdown_str
    >>> html_to_markdown_str("<h1>Title</h1><p>some_identifier</p>")
    '# Title\\n\\nsome_identifier\\n'

:func:`scraped.html_to_markdown` (several documents, files, directories, saving)
is built on the same helpers, so the two always agree on the defaults.
"""

import re
import sys
import threading
from collections.abc import Iterator, Mapping
from typing import Optional, Tuple

from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag
from markdownify import MarkdownConverter

#: Tags whose *content* is never part of the document text. ``markdownify``
#: already drops ``script``/``style``, but not ``<title>``, so the whole head is
#: removed before conversion (``html2text``, which this replaced, ignored it too).
NON_CONTENT_TAGS = ("head", "script", "style", "noscript")

#: Defaults for the HTML->Markdown conversion. Override any of them by passing
#: the same keyword to :func:`html_to_markdown_str` or :func:`scraped.html_to_markdown`.
HTML_TO_MARKDOWN_DEFAULTS = {
    "heading_style": "ATX",  # "# Title", not the underlined setext form
    "bullets": "*",
    "escape_underscores": False,  # keeps identifiers like ``foo_bar`` readable
    "escape_asterisks": False,
}

#: BeautifulSoup parser used by default: the stdlib one, no extra dependency.
#: ``parser="lxml"`` (when installed) parses leniently like a browser: omitted
#: ``</li>`` / ``</td>`` ... work.
DFLT_HTML_PARSER = "html.parser"

#: An opening/closing code fence (any indentation: fences nest in list items).
_CODE_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")

#: Recursion limit used (temporarily) to retry a page nested too deeply for the
#: default one: ``markdownify`` recurses once per nesting level. Python < 3.11
#: spends C stack on every Python call, so the retry runs in a thread with
#: :data:`DEEP_HTML_THREAD_STACK_BYTES` of stack, which makes the high limit safe there too.
DEEP_HTML_RECURSION_LIMIT = 100_000
#: Windows refuses a thread stack of 256 MiB or more (CPython's ``THREAD_MAX_STACKSIZE``).
DEEP_HTML_THREAD_STACK_BYTES = (
    (255 if sys.platform == "win32" else 512) * 1024 * 1024
)  # virtual: only touched pages cost memory

#: Serialises the temporary raise of the (process-wide) recursion limit, so two
#: threads retrying deep pages cannot leave the raised value behind as "previous".
_recursion_limit_lock = threading.Lock()

#: Permalink-anchor texts (Sphinx ``headerlink``, MkDocs ``toclink``, ...) that
#: carry no content and would otherwise become ``[¶](#section)`` on every heading.
_PERMALINK_TEXTS = frozenset({"¶", "#", "§", "🔗"})
_PERMALINK_CLASSES = frozenset(
    {"headerlink", "toclink", "anchor", "permalink", "header-anchor"}
)

#: Containers whose only job is nesting: one with a single element child and no text of
#: its own renders exactly as that child, so :func:`_prepare_soup` unwraps it (this is what
#: keeps ``markdownify``'s per-level cost from adding up on deeply nested pages).
_WRAPPER_TAGS = ("div", "span", "section", "article", "main", "font", "center")

#: Where a line of text may start in the rendered markdown: a marker there (``- ``,
#: ``1. ``, ``# ``, ``> ``) would turn plain text into a list, heading or quote.
_LINE_START_CONTAINERS = frozenset(
    "p div li dd dt blockquote section article main center body caption figcaption "
    "ul ol dl table thead tbody tfoot tr".split()  # stray text directly inside lists and tables
)
_LINE_START_MARKER_RE = re.compile(r"^(?:[-+*>]|#{1,6}|\d{1,9}[.)])(?=\s|$)")
#: A whole line that markdown reads as a rule (``---``, ``* * *``, ``___``) or as a setext
#: underline (``=``, ``==``, ``--`` under a ``<br>``-separated title).
_RULE_LINE_RE = re.compile(r"^(?:[=-]+|([-*_=])(?:\s*\1){2,})$")
#: A line that opens a fenced code block (``` or ~~~, with an info string): it would swallow
#: what follows, the next real ``<pre>`` fence included.
_FENCE_LINE_RE = re.compile(r"^(?:`{3,}|~{3,})")
#: A GFM table delimiter row (``|---|:--:|``, ``--|--``): it turns the line above into a header.
_TABLE_DELIMITER_RE = re.compile(r"^[|:\- ]*-[|:\- ]*$")

#: Tags that end a line (and so start a new one): blocks, their parts, ``<br>`` and ``<hr>``.
_LINE_BREAK_TAGS = frozenset(
    "div p ul ol dl table pre blockquote section article main header footer nav aside "
    "form fieldset figure address details center li dd dt tr tbody thead tfoot hr br "
    "caption figcaption h1 h2 h3 h4 h5 h6".split()
)
#: Tags that end a paragraph of inline content (``<br>`` does not: it is inside one).
_BLOCK_END_TAGS = _LINE_BREAK_TAGS - {"br"}

#: Inline tags that render as their content alone (no markers around it).
_TRANSPARENT_INLINE_TAGS = frozenset(
    {"span", "font", "label", "small", "abbr", "sub", "sup"}
)

#: Tags written as an inline code span (backticks) when not inside ``<pre>``.
_INLINE_CODE_TAGS = ("code", "kbd", "samp")

_BLOCK_TAGS = ("div", "p", "ul", "ol", "dl", "table", "pre", "blockquote", "section")
_INLINE_TAGS = frozenset(
    "a b i u em strong span code small font label abbr cite mark sub sup".split()
)
_HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")

#: Whitespace that is not significant outside ``<pre>``.
_WHITESPACE_RUN_RE = re.compile(r"[ \t\n\r\f]+")


def _outside_code_fences(markdown: str) -> Iterator[Tuple[bool, str]]:
    """Split *markdown* into ``(is_fenced_code, text)`` chunks.

    A fence may be indented (fences nest in list items). A closing fence must use
    the opening fence's character, be at least as long, and carry nothing else
    (CommonMark). An unterminated fence keeps everything after it marked as code,
    which is the conservative choice: whitespace inside code is content.

    >>> list(_outside_code_fences("a\\n```\\nb\\n```\\nc\\n"))
    [(False, 'a\\n'), (True, '```\\nb\\n```\\n'), (False, 'c\\n')]
    """
    chunk: list = []
    fence = ""
    for line in markdown.splitlines(keepends=True):
        match = _CODE_FENCE_RE.match(line)
        if not fence:
            if match:
                yield False, "".join(chunk)
                chunk, fence = [line], match.group(1)
            else:
                chunk.append(line)
        else:
            chunk.append(line)
            closes = (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= len(fence)
                and not line.strip().strip(fence[0])
            )
            if closes:
                yield True, "".join(chunk)
                chunk, fence = [], ""
    yield bool(fence), "".join(chunk)


def _collapse_blank_runs(markdown: str) -> str:
    """Collapse runs of blank lines to a single one, *outside code blocks*.

    Two blank lines between top-level ``def``s is PEP 8, so a global
    ``re.sub(r"\\n{3,}", "\\n\\n", ...)`` would silently rewrite the source code
    on every technical page scraped. Fenced regions pass through untouched.

    >>> _collapse_blank_runs("a\\n\\n\\n\\nb\\n")
    'a\\n\\nb\\n'
    >>> _collapse_blank_runs("```\\na\\n\\n\\n\\nb\\n```\\n")
    '```\\na\\n\\n\\n\\nb\\n```\\n'
    >>> _collapse_blank_runs("````\\n```\\n\\n\\n\\n```\\n````\\n")
    '````\\n```\\n\\n\\n\\n```\\n````\\n'
    """
    return "".join(
        text if is_code else re.sub(r"\n{3,}", "\n\n", text)
        for is_code, text in _outside_code_fences(markdown)
    )


def _resolve_markdownify_options(overrides: Mapping) -> dict:
    """Merge *overrides* over :data:`HTML_TO_MARKDOWN_DEFAULTS`, validating names.

    ``MarkdownConverter`` silently ignores options it does not know, so a typo --
    or an option name carried over from ``html2text``, which this module used
    before -- would be a quiet no-op rather than an error. Raise instead.
    """
    known = {k for k in vars(MarkdownConverter.DefaultOptions) if not k.startswith("_")}
    unknown = sorted(set(overrides) - known)
    if unknown:
        raise TypeError(
            f"Unknown markdownify option(s): {', '.join(unknown)}. "
            "These are `markdownify.MarkdownConverter` options; the `html2text` "
            "options this function used to accept (body_width, ignore_links, "
            "unicode_snob, ...) no longer apply. "
            f"Valid options are: {', '.join(sorted(known))}."
        )
    return {**HTML_TO_MARKDOWN_DEFAULTS, **overrides}


#: The characters of ordinary text that can turn into markdown or html: a backslash, ``<``,
#: ``>``, ``[``, ``]``, ``&``, a backtick and ``~`` (a run of three, at a line start,
#: opens a fence, and text can be split into pieces no line-start pass sees whole).
#: ``= + | -`` and the like stay as they are (``escape_misc`` escapes them too, which
#: costs tokens and reads badly): a marker that opens a list, heading, quote, rule, fence
#: or table row at a line start is escaped by the line-start pass instead.
NARROW_TEXT_SPECIALS = "\\<>[]&`~"
_NARROW_TEXT_SPECIALS_RE = re.compile("[" + re.escape(NARROW_TEXT_SPECIALS) + "]")
_ONLY_EMPHASIS_RE = re.compile(r"[\s*_]*[*_][\s*_]*")


def narrow_text_escape(text: str) -> str:
    r"""Backslash-escape the characters of text that markdown or html would act on, and no others.

    A ``text_escape`` for :func:`html_to_markdown_str`: it runs on each text node outside
    ``pre``, ``code``, ``kbd`` and ``samp`` of the tree actually converted, so text that
    merely *displays* ``<script>`` or ``[x](javascript:..)`` stays literal text.

    >>> narrow_text_escape("a=b + c | e - f; [x] <b> & `y` ~ \\z")
    'a=b + c | e - f; \\[x\\] \\<b\\> \\& \\`y\\` \\~ \\\\z'
    """
    if _ONLY_EMPHASIS_RE.fullmatch(text):
        # text made of nothing but ``*`` and ``_``: next to the converter's own ``**`` or ``*``
        # markers it would fuse into a rule (``<b>*</b>`` is ``*****``)
        # only whitespace, ``*`` and ``_`` here: return now, or the specials pass below
        # would escape the backslashes just written
        return text.replace("*", "\\*").replace("_", "\\_")
    return _NARROW_TEXT_SPECIALS_RE.sub(r"\\\g<0>", text)


#: Tags the converter writes with markers of its own around their content.
_MARKED_INLINE_TAGS = ("b", "strong", "i", "em", "s", "del", "a")


#: Where a marker cannot reach across: blocks and table cells.
_MARKER_BARRIERS = _BLOCK_END_TAGS | {"td", "th", "tr", "caption"}


def _renders_nothing(node) -> bool:
    """A comment, doctype, empty string or empty inline tag: invisible to the markers."""
    stack = [node]  # no recursion: pages can nest hundreds of levels deep
    while stack:
        node = stack.pop()
        if isinstance(node, (Comment, Doctype)):
            continue
        if isinstance(node, NavigableString):
            if node:
                return False
        elif node.name in ("br", "img"):
            return False
        else:
            stack.extend(node.contents)
    return True


def _facing_char(node, side: str) -> str:
    """The character of ``node``'s text that meets what stands before it on ``side``.

    ``''`` when there is none: no node, a tag with no text, or a block (:data:`_MARKER_BARRIERS`),
    which starts a line of its own.
    """
    edge = 0 if side == "next" else -1
    while isinstance(node, Tag):
        if node.name in _MARKER_BARRIERS:
            return ""
        inner = [c for c in node.contents if not _renders_nothing(c)]
        node = inner[edge] if inner else None
    if node is None:
        return ""
    return node[:1] if side == "next" else node[-1:]


def _touches_marker(text, side: str, *, include_links: bool = True) -> Optional[str]:
    """What marker ``text``'s ``side`` (``'previous'`` or ``'next'``) edge touches.

    ``'parent'`` when it is the edge of a marked tag's own content (where the converter
    moves whitespace outside the markers, so whitespace does not separate), ``'sibling'``
    when a marked tag stands right beside it, else ``None``.
    """

    def is_marked(tag):
        if tag.name == "a":
            return include_links and _is_link(tag)
        return tag.name in _MARKED_INLINE_TAGS

    edge = 0 if side == "next" else -1
    node = text
    while True:
        sibling = getattr(node, f"{side}_sibling")
        while sibling is not None and _renders_nothing(sibling):
            sibling = getattr(sibling, f"{side}_sibling")
        if sibling is not None:
            while isinstance(sibling, Tag):
                if sibling.name in _MARKER_BARRIERS:
                    return None
                if is_marked(sibling):
                    return "sibling"
                inner = [c for c in sibling.contents if not _renders_nothing(c)]
                if not inner:
                    return None
                sibling = inner[edge]
            return None
        node = node.parent
        if node is None or node.name in _MARKER_BARRIERS:
            return None
        if is_marked(node):
            # Against a letter outside (``<b>Price*</b>s``) an escaped run would stop
            # the closing marker from closing: leave the text as it is. Not so when the
            # converter writes a space outside the marker (it does so for " " only).
            inner = str(text)
            if (inner[-1:] if side == "next" else inner[:1]) != " ":
                outside = getattr(node, f"{side}_sibling")
                while isinstance(outside, (Comment, Doctype)):
                    outside = getattr(outside, f"{side}_sibling")
                if _facing_char(outside, side).isalnum() or _plain_letter_beyond(
                    node, side, include_links=include_links
                ):
                    return None
            return "parent"


def _plain_letter_beyond(tag, side: str, *, include_links: bool = True) -> bool:
    """Whether plain text with a letter or digit meets ``tag``'s markers on ``side``.

    Deliberately narrow, so that doubt leaves the run escaped: the climb goes only
    out of (and looks only into) emphasis and tags written as their content alone
    (:func:`_renders_bare`), and stops at blocks and at any other tag, whose own
    output may already separate.
    """
    transparent = _TRANSPARENT_INLINE_TAGS | (set() if include_links else {"a"})

    def is_bare(node):
        return node.name not in _MARKER_BARRIERS and _renders_bare(node, transparent)

    edge = 0 if side == "next" else -1
    node = tag
    while node is not None and (
        node.name in ("b", "strong", "i", "em") or is_bare(node)
    ):
        sibling = getattr(node, f"{side}_sibling")
        while isinstance(sibling, Comment) or (
            isinstance(sibling, Tag) and is_bare(sibling) and _renders_nothing(sibling)
        ):
            sibling = getattr(sibling, f"{side}_sibling")
        if sibling is not None:
            while isinstance(sibling, Tag) and is_bare(sibling):
                sibling = [c for c in sibling.contents if not _renders_nothing(c)][edge]
            if not isinstance(sibling, NavigableString):
                return False
            return _facing_char(sibling, side).isalnum()
        node = node.parent
    return False


def _escape_edge_runs(escaped: str, text, *, include_links: bool = True) -> str:
    r"""Escape a ``*``/``_`` run at an edge of ``text`` that would merge with a marker.

    Works on the already escaped string, so a character that already carries a
    backslash is left alone. String slicing, not a regex: ``[*_]+`` anchored at the
    end is quadratic on a long run of stars in the middle of a text.
    """

    def backslashed(run):
        return "".join("\\" + char for char in run)

    for side in ("previous", "next"):
        core = escaped.strip()
        edge = core[:1] if side == "previous" else core[-1:]
        if edge not in ("*", "_"):  # nothing to escape: spare the tree walk
            continue
        touch = _touches_marker(text, side, include_links=include_links)
        if touch is None:
            continue
        if side == "previous":
            body = escaped.lstrip() if touch == "parent" else escaped
            run = body[: len(body) - len(body.lstrip("*_"))]
            start = len(escaped) - len(body)
        else:
            body = escaped.rstrip() if touch == "parent" else escaped
            run = body[len(body.rstrip("*_")) :]
            start = len(body) - len(run)
            head = escaped[:start]
            if run and (len(head) - len(head.rstrip("\\"))) % 2:  # first is escaped
                start, run = start + 1, run[1:]
        if run:
            escaped = escaped[:start] + backslashed(run) + escaped[start + len(run) :]
    return escaped


def _check_text_escape(text_escape, options: Mapping, clean: bool) -> None:
    """Refuse the combinations in which ``text_escape`` would not do its job."""
    if text_escape is None:
        return
    if not callable(text_escape):
        raise TypeError("text_escape must be a function str -> str")
    if options.get("escape_misc"):
        raise ValueError("pass text_escape or escape_misc, not both")
    if not clean:
        raise ValueError(
            "text_escape needs clean=True: the cleaning passes escape the text of the "
            "very tree that is converted, and the line starts that no text escape can cover"
        )


def _make_converter(**options):
    """A ``MarkdownConverter`` whose ``<pre>`` fences outgrow any backticks in the code."""

    class _Converter(MarkdownConverter):
        def convert_pre(self, el, text, *args, **kwargs):
            out = super().convert_pre(el, text, *args, **kwargs)
            longest = max(
                (len(run) for run in re.findall(r"`+", text or "")), default=0
            )
            if out and longest >= 3:
                fence = "`" * (longest + 1)
                head, _, tail = out.partition("```")
                body, _, rest = tail.rpartition("\n```")
                out = f"{head}{fence}{body}\n{fence}{rest}"
            return out

    return _Converter(**options)


def _parse_html(html: str, parser: str = DFLT_HTML_PARSER):
    """Parse *html* with the BeautifulSoup *parser* (``"lxml"`` is lenient like a browser)."""
    return BeautifulSoup(html, parser)


def _escape_line_start(text: str) -> str:
    r"""Backslash-escape a list/heading/quote marker at the start of ``text``.

    >>> for t in ("- a", "1. a", "# a", "> a", "a - b", "-1", "---", "* * *", "===", "=", "--"):
    ...     print(_escape_line_start(t))
    \- a
    1\. a
    \# a
    \> a
    a - b
    -1
    \---
    \* * *
    \===
    \=
    \--
    >>> for t in ("~~~", "```js", "|---|:-:|", "a | b", "x ~~~"):
    ...     print(_escape_line_start(t))
    \~~~
    \```js
    \|---|:-:|
    a | b
    x ~~~
    """
    stripped = text.strip()
    if (
        _RULE_LINE_RE.match(stripped)
        or _FENCE_LINE_RE.match(stripped)
        or ("-" in stripped and "|" in stripped and _TABLE_DELIMITER_RE.match(stripped))
    ):
        return f"\\{text}"
    m = _LINE_START_MARKER_RE.match(text)
    if m is None:
        return text
    marker = m.group()
    if marker[0].isdigit():
        return f"{marker[:-1]}\\{marker[-1]}{text[m.end() :]}"
    return f"\\{marker}{text[m.end() :]}"


def _escape_line_after_lead(line: str) -> str:
    """:func:`_escape_line_start` on a line after its leading whitespace (a non-breaking space included)."""
    stripped = line.lstrip()
    return line[: len(line) - len(stripped)] + _escape_line_start(stripped)


def _only_child(tag):
    """The one element ``tag`` merely wraps (see :func:`_unwrap_wrapper_chains`), else ``None``."""
    if tag.name not in _WRAPPER_TAGS:
        return None
    inline = tag.name in ("span", "font")
    kids = []
    for c in tag.contents:
        if inline or not (type(c) is NavigableString and not c.strip()):
            kids.append(c)
            if len(kids) > 1:
                return None  # stop at the second: a wide parent is not scanned once per child
    if len(kids) != 1 or getattr(kids[0], "name", None) is None:
        return None
    if kids[0].name == "pre":
        return None  # a ``code_language_callback`` reads the wrapper's attributes
    if inline or kids[0].name in _BLOCK_TAGS + _HEADING_TAGS:
        return kids[0]
    return None


def _set_children(parent, children) -> None:
    """Make ``children`` the content of ``parent``, in one pass (each extract knows its index)."""
    kids = list(parent.contents)
    for i in range(len(kids) - 1, -1, -1):
        kids[i].extract(_self_index=i)
    for child in children:
        parent.append(child)


def _replace_nodes(pairs) -> None:
    """Replace many nodes at once: ``(old, new)`` pairs, ``new`` a node or ``None`` (remove).

    ``bs4`` finds a node among its siblings by scanning, so replacing the nodes of one long
    sibling list one by one is quadratic (a 0.1 MB page of ``[<br>`` took 13 s). Each parent
    of a replaced node has its children rebuilt once instead.
    """
    by_parent: dict[int, tuple] = {}
    for old, new in pairs:
        parent = old.parent
        if parent is not None:
            by_parent.setdefault(id(parent), (parent, {}))[1][id(old)] = new
    for parent, mapping in by_parent.values():
        rebuilt = []
        for kid in list(parent.contents):
            if id(kid) in mapping:
                new = mapping[id(kid)]
                if isinstance(new, (list, tuple)):  # several nodes in its place
                    rebuilt.extend(new)
                elif new is not None:
                    rebuilt.append(new)
            else:
                rebuilt.append(kid)
        _set_children(parent, rebuilt)


def _replace_texts(pairs) -> None:
    """:func:`_replace_nodes` for text: ``(node, new text)`` pairs."""
    _replace_nodes([(node, NavigableString(text)) for node, text in pairs])


def _unwrap_wrapper_chains(soup) -> None:
    """Replace each chain of containers that only nest (:data:`_WRAPPER_TAGS`) by its innermost element, in place.

    A block wrapper holding just one block element (and whitespace), or an inline wrapper
    holding just one element, renders as that element alone. Each chain is replaced once,
    so a page nested thousands of levels deep of such wrappers costs one step, not one per level.
    """
    pairs = []
    for head in _tags_under(soup, _WRAPPER_TAGS):
        if head.parent is None or _only_child(head.parent) is head:
            continue  # gone, or inside a chain whose head replaces it
        inner = _only_child(head)
        if inner is None:
            continue
        while (child := _only_child(inner)) is not None:
            inner = child
        pairs.append((head, inner))
    _replace_nodes(pairs)


def _tags_under(el, names, *, with_href: bool = False) -> list:
    """The tags named in ``names`` below ``el``, in document order.

    A plain walk of ``el.descendants``: much cheaper on large pages than
    ``find_all``, whose per-node filter machinery dominated the pre-pass.
    """
    return [
        d
        for d in el.descendants
        if getattr(d, "name", None) in names and (not with_href or d.has_attr("href"))
    ]


def _is_text(node) -> bool:
    """Whether ``markdownify`` writes ``node`` as text: any string but a comment or a doctype.

    That includes the subclasses bs4 makes for ``<rt>``, ``<rp>`` and ``<template>``
    text, and (``html.parser``) CDATA and processing instructions: every one of them must
    be escaped like the rest, or a page hides live markup there.
    """
    return isinstance(node, NavigableString) and not isinstance(
        node, (Comment, Doctype)
    )


def _strings_under(el) -> list:
    """The text nodes below ``el`` (see :func:`_is_text`; a cheap stand-in for ``el.find_all(string=True)``)."""
    return [d for d in el.descendants if _is_text(d)]


def _has_descendant(el, names) -> bool:
    """Whether a tag named in ``names`` is below ``el`` (a cheap ``el.find(names) is not None``)."""
    return any(getattr(d, "name", None) in names for d in el.descendants)


_CELLS = ("td", "th")
_ROW_PARTS = ("tr", "thead", "tbody", "tfoot")


def _complete_tables(soup) -> None:
    """Give every run of stray cells a row, and every run of stray rows a table (in place).

    lxml and ``html.parser`` keep a ``<td>`` outside a ``<tr>`` (and a ``<tr>`` outside a
    ``<table>``) where it stands. ``markdownify`` writes such a cell as ``text |`` with no
    leading pipe, so its text opens a line, and a table with nothing around it runs on into
    the line after it (a code span below it becomes a continuation row, and a pipe in it
    splits the span). A run of cells becomes ``tr``, and a run of cells or rows with no
    ``table`` above becomes ``table > tr``, which ``markdownify`` ends with a blank line.
    Each affected parent is rebuilt once (a per-run ``extract`` rescans the children).
    Nothing inside ``<pre>`` is touched: it is text there.
    """
    parents = {}
    for el in _tags_under(soup, _CELLS + _ROW_PARTS):
        parent = el.parent
        if parent is None or el.find_parent("pre") is not None:
            continue
        if el.name in _CELLS and parent.name == "tr":
            continue
        if el.name in _ROW_PARTS and el.find_parent("table") is not None:
            continue
        parents[id(parent)] = parent
    for parent in parents.values():
        in_table = parent.name == "table" or parent.find_parent("table") is not None
        kids = list(parent.contents)
        for i in range(len(kids) - 1, -1, -1):
            kids[i].extract(_self_index=i)
        i = 0
        while i < len(kids):
            first = getattr(kids[i], "name", None)
            if first not in _CELLS + _ROW_PARTS or (first in _ROW_PARTS and in_table):
                parent.append(kids[i])
                i += 1
                continue
            kind = _CELLS if first in _CELLS else _ROW_PARTS
            run = []
            while i < len(kids) and (
                getattr(kids[i], "name", None) in kind
                or isinstance(kids[i], Comment)
                or (_is_text(kids[i]) and not kids[i].strip())
            ):
                run.append(kids[i])
                i += 1
            if first in _CELLS:
                wrapper = soup.new_tag("tr")
                for node in run:
                    wrapper.append(node)
                if not in_table:
                    table = soup.new_tag("table")
                    table.append(wrapper)
                    wrapper = table
            else:
                wrapper = soup.new_tag("table")
                for node in run:
                    wrapper.append(node)
            parent.append(wrapper)


#: Inline tags ``markdownify`` writes with a marker around their (trimmed) content.
_MARKED_INLINE = ("a", "b", "strong", "i", "em", "s", "del", "q", "sub", "sup")
_SAME_MARKER = {
    "b": ("b", "strong"),
    "strong": ("b", "strong"),
    "i": ("i", "em"),
    "em": ("i", "em"),
    "s": ("s", "del"),
    "del": ("s", "del"),
}


def _ends_with_code(node, transparent=_TRANSPARENT_INLINE_TAGS) -> bool:
    """Whether the rendered text of ``node`` ends in a code span (looking through bare inline tags)."""
    while getattr(node, "name", None) is not None:
        if node.name in _INLINE_CODE_TAGS:
            return True
        if node.name not in transparent:
            return False
        kids = [k for k in node.contents if not (_is_text(k) and not k.strip())]
        if not kids or _is_text(kids[-1]):
            return False
        node = kids[-1]
    return False


def _follows_code(node, transparent=_TRANSPARENT_INLINE_TAGS) -> bool:
    """Whether a code span ends right where ``node`` begins, with nothing (not even a space) between."""
    while node is not None:
        previous = node.previous_sibling
        if previous is not None:
            return getattr(previous, "name", None) is not None and _ends_with_code(
                previous, transparent
            )
        parent = node.parent
        if parent is None or parent.name not in transparent:
            return False
        node = parent
    return False


def _separate_markers(soup) -> None:
    """Keep the markers ``markdownify`` writes from fusing into something else (in place).

    - A ``<pre>`` inside an inline tag (``b``, ``a``, ``del`` ...): the converter trims the
      whitespace around inline content, so the marker sticks to the fence (``**```` ``) and
      the page's code is no longer in a fence. The inline tags around it are unwrapped.
    - A bold, italic or strike nested in the same kind writes ``~~~~x~~~~`` (a fence
      opener) or ``****`` (a rule): the inner one is unwrapped.
    - Two code spans with nothing between them: the closing and the opening backticks
      join into one longer run and shift both spans. A space goes between.
    """
    for pre in _tags_under(soup, ("pre",)):
        for ancestor in pre.find_parents(_MARKED_INLINE):
            ancestor.unwrap()
    for tag in _tags_under(soup, tuple(_SAME_MARKER)):
        if (
            tag.parent is not None
            and tag.find_parent(_SAME_MARKER[tag.name]) is not None
        ):
            tag.unwrap()
    _replace_nodes(
        [
            (code, [NavigableString(" "), code])
            for code in _tags_under(soup, _INLINE_CODE_TAGS)
            if code.find_parent("pre") is None and _follows_code(code)
        ]
    )


def _is_link(node) -> bool:
    """Whether ``node`` is an ``<a>`` that ``markdownify`` writes as a link (it has an address)."""
    return getattr(node, "name", None) == "a" and bool((node.get("href") or "").strip())


def _paragraph_after_lists(soup) -> None:
    """Inline content right after a list would be glued onto its last item: it becomes a paragraph of its own.

    Each parent holding such a list has its children rebuilt once (one ``insert_after`` and
    ``extract`` per list is quadratic on a page with thousands of them).
    """
    parents = {}
    for sub in _tags_under(soup, ("ul", "ol", "dl")):
        if sub.parent is not None:
            parents[id(sub.parent)] = sub.parent
    for parent in parents.values():
        kids = list(parent.contents)
        plan, i = [], 0  # ("keep", node) or ("wrap", [nodes])
        while i < len(kids):
            kid = kids[i]
            plan.append(("keep", kid))
            i += 1
            if getattr(kid, "name", None) not in ("ul", "ol", "dl"):
                continue
            first = kids[i] if i < len(kids) else None
            if (
                first is None
                or not first.get_text(strip=True)
                or getattr(first, "name", None) in _BLOCK_END_TAGS
            ):
                continue
            run = []
            while (
                i < len(kids) and getattr(kids[i], "name", None) not in _BLOCK_END_TAGS
            ):
                run.append(kids[i])
                i += 1
            plan.append(("wrap", run))
        if not any(kind == "wrap" for kind, _ in plan):
            continue
        for index in range(len(kids) - 1, -1, -1):
            kids[index].extract(_self_index=index)
        for kind, item in plan:
            if kind == "keep":
                parent.append(item)
            else:
                paragraph = soup.new_tag("p")
                for node in item:
                    paragraph.append(
                        node
                    )  # (the plan keeps each node in one place only)
                parent.append(paragraph)


#: The tags whose text ``markdownify`` writes as is (its ``_noformat`` set): no escaping inside.
_NOFORMAT_TAGS = ("pre", "code", "kbd", "samp")


def _prepare_soup(
    soup,
    *,
    escape_line_start: bool = True,
    include_links: bool = True,
    text_escape=None,
    stripped=(),
) -> None:
    """Fix the shapes ``markdownify`` renders badly (in place).

    ``escape_line_start`` backslash-escapes text that would otherwise open a list, heading
    or quote (the converter's own ``escape_misc`` is off, being too noisy). With
    ``include_links=False`` an ``<a>`` renders as its text alone, so it is transparent.
    ``text_escape`` (``str -> str``) escapes every text node outside :data:`_NOFORMAT_TAGS`
    of this very tree (the one that is then converted), before the line-start pass so the
    two do not escape each other's backslashes.
    """
    _replace_nodes([(tag, None) for tag in _tags_under(soup, NON_CONTENT_TAGS)])
    _unwrap_wrapper_chains(soup)
    # Permalink anchors on headings are noise, not content ("see § 3" is content).
    for a in _tags_under(soup, ("a",), with_href=True):
        if (
            a.get_text(strip=True) in _PERMALINK_TEXTS
            and a["href"].startswith("#")
            and (
                _PERMALINK_CLASSES.intersection(a.get("class") or ())
                or a.find_parent(_HEADING_TAGS + ("dt",)) is not None
            )
        ):
            a.decompose()
    # Bare markdown link destinations break on spaces and parentheses (and a quote, which
    # some renderers read as the start of a title).
    for a in _tags_under(soup, ("a",), with_href=True):
        a["href"] = re.sub(
            r"[ ()'\"]", lambda m: f"%{ord(m.group()):02X}", a["href"].strip()
        )
    # A non-breaking space is not a character of code (it makes pasted code invalid) and
    # would keep a heading from matching the page title: it is a plain space there.
    _replace_texts(
        [
            (text, text.replace("\xa0", " "))
            for el in _tags_under(soup, ("pre", "textarea") + _HEADING_TAGS)
            for text in _strings_under(el)
            if "\xa0" in text
        ]
    )
    _complete_tables(soup)
    _separate_markers(soup)
    # An inline code span is one line: a ``<br>`` or a block inside it would end the
    # paragraph, leaving what follows outside the backticks.
    for el in _tags_under(soup, _INLINE_CODE_TAGS):
        if el.find_parent("pre") is not None:
            continue
        for inner in _tags_under(el, _BLOCK_END_TAGS | {"br", "td", "th", "caption"}):
            if inner.name == "br":
                inner.replace_with(" ")
            else:
                inner.insert_before(" ")
                inner.insert_after(" ")
                inner.unwrap()
    # Source newlines/indentation are not significant outside <pre>; left in, a
    # line starting with "# " or "- " would turn a paragraph into a heading/list.
    verbatim = {
        id(string)
        for el in _tags_under(soup, ("pre", "textarea"))
        for string in _strings_under(el)
    }
    collapsed = []
    for text in _strings_under(soup):
        if id(text) not in verbatim:
            one_space = _WHITESPACE_RUN_RE.sub(" ", text)
            if one_space != text:  # most nodes are already clean: skip the tree surgery
                collapsed.append((text, one_space))
    _replace_texts(collapsed)
    _paragraph_after_lists(soup)
    # `<a><h2>T</h2></a>` would render as `[## T](url)`: put the link inside. Before the
    # escaping passes: once the link is unwrapped, the text before its heading opens a line.
    for a in _tags_under(soup, ("a",), with_href=True):
        if not _has_descendant(a, _BLOCK_TAGS + _HEADING_TAGS):
            continue
        for heading in a.find_all(_HEADING_TAGS):
            if heading.find("a") is None:
                link = soup.new_tag("a", href=a["href"])
                link.extend(list(heading.contents))
                heading.append(link)
        if a.find(_HEADING_TAGS) is not None:
            a.unwrap()
    if text_escape is not None:
        noformat = {
            id(string)
            for el in _tags_under(soup, _NOFORMAT_TAGS)
            for string in _strings_under(el)
        }
        in_cell = {
            id(string)
            for el in _tags_under(soup, ("td", "th"))
            if el.find_parent("pre") is None  # inside <pre> it is text, not a cell
            for string in _strings_under(el)
        }
        escaped_texts = []
        for text in _strings_under(soup):
            if id(text) in noformat:
                # A pipe inside a code span still ends the cell in strict GFM (cmark-gfm
                # splits the row before it reads the span), which GFM undoes: ``\|``.
                if id(text) in in_cell and "|" in text:
                    escaped_texts.append((text, str(text).replace("|", "\\|")))
                continue
            escaped = text_escape(str(text))
            if not isinstance(escaped, str):
                raise TypeError(
                    f"text_escape must return a str, not {type(escaped).__name__}"
                )
            escaped = _escape_edge_runs(escaped, text, include_links=include_links)
            if id(text) in in_cell:
                escaped = escaped.replace("|", "\\|")  # a pipe would end the table cell
            if escaped.endswith("!") and _is_link(text.next_element):
                # `!` right before a link is an image: the renderer would fetch its address
                escaped = escaped[:-1] + "\\!"
            if escaped != text:
                escaped_texts.append((text, escaped))
        _replace_texts(escaped_texts)
        if (
            escape_line_start
        ):  # <textarea> keeps its newlines: every line may open a block
            _replace_texts(
                [
                    (
                        text,
                        "\n".join(map(_escape_line_after_lead, str(text).split("\n"))),
                    )
                    for el in _tags_under(soup, ("textarea",))
                    for text in _strings_under(el)
                ]
            )
    if escape_line_start:
        _escape_line_starts(
            soup, verbatim, include_links=include_links, stripped=stripped
        )


def _renders_bare(tag, transparent) -> bool:
    """Whether ``markdownify`` writes ``tag``'s content with nothing around it.

    True for the ``transparent`` tags, for an ``<a>`` without ``href``, and for every tag
    ``markdownify`` has no converter for (``cite``, ``mark``, ``ins``, ``u``, ``time``,
    ``header``, ``aside``, ``nav``, ``summary`` ...): the converter table is the source,
    not a hand-kept list. Text opening such a tag opens the line the tag itself opens.
    """
    name = tag.name
    if name in transparent:
        return True
    if name == "a":
        return not (
            tag.get("href") or ""
        ).strip()  # no (or an empty) address: just the text
    if name == "video":  # markdownify writes a link only for a video that has a source
        return not (tag.get("src") or tag.find("source"))
    return not hasattr(MarkdownConverter, f"convert_{name}") and not (
        name in _HEADING_TAGS or name == "table"
    )


def _opens_a_line(text, *, transparent=_TRANSPARENT_INLINE_TAGS) -> bool:
    """Whether ``text`` starts a line of the rendered markdown: nothing but whitespace
    precedes it in its block container (looking through inline wrappers like ``<b>``), or
    only a ``<br>`` / block element does."""
    node = text
    while True:
        for sibling in node.previous_siblings:
            if _is_text(sibling):
                if sibling.strip():
                    return False
            elif getattr(sibling, "name", None) is not None:
                if sibling.name in _LINE_BREAK_TAGS:
                    return True
                shows_image = (
                    "img" not in transparent
                )  # a stripped <img> renders nothing
                if sibling.get_text(strip=True) or (
                    shows_image
                    and (sibling.name == "img" or sibling.find("img") is not None)
                ):
                    return False  # inline content before it on the line
                # an empty inline tag (``<a id=x></a>``) renders nothing: look further back
        parent = node.parent
        if parent is None:
            return True  # walked up to the start of the document through bare tags only
        if parent.name in _LINE_START_CONTAINERS:
            return True
        if not _renders_bare(parent, transparent):
            return False  # e.g. <b>: the line starts with its ``**``, not with the text
        node = parent


def _escape_line_starts(
    soup, verbatim: set, *, include_links: bool = True, stripped=()
) -> None:
    """Escape marker-looking text at the start of a block (see :func:`_escape_line_start`).

    ``stripped`` names the tags the converter is told to render as their text alone
    (its ``strip`` option: images when ignored, links when not kept ...).
    """
    transparent = (
        _TRANSPARENT_INLINE_TAGS
        | (frozenset() if include_links else frozenset({"a"}))
        | frozenset(stripped)
    )
    escaped = []
    for text in _strings_under(soup):
        if id(text) in verbatim:
            continue
        stripped = text.lstrip()
        core = stripped.rstrip()
        looks_like_markup = (
            _LINE_START_MARKER_RE.match(stripped)
            or _RULE_LINE_RE.match(core)
            or _FENCE_LINE_RE.match(core)
            or ("-" in core and "|" in core and _TABLE_DELIMITER_RE.match(core))
        )
        if looks_like_markup and _opens_a_line(text, transparent=transparent):
            lead = text[: len(text) - len(stripped)]
            escaped.append((text, lead + _escape_line_start(stripped)))
    _replace_texts(escaped)  # all at once: replacing them one by one is quadratic


def _convert_deep(converter, soup) -> str:
    """Convert ``soup`` in a big-stack thread under a raised recursion limit.

    Both the recursion limit and ``threading.stack_size`` are process-wide, so one
    raiser at a time (``_recursion_limit_lock``); both are restored afterwards.
    """
    result: list = []

    def work():
        try:
            result.append((converter.convert_soup(soup), None))
        except BaseException as e:  # re-raised in the caller's thread
            result.append((None, e))

    with _recursion_limit_lock:
        previous_limit = sys.getrecursionlimit()
        previous_stack = threading.stack_size()
        sys.setrecursionlimit(max(previous_limit, DEEP_HTML_RECURSION_LIMIT))
        try:
            threading.stack_size(DEEP_HTML_THREAD_STACK_BYTES)
            thread = threading.Thread(target=work, daemon=True)
            thread.start()
            thread.join()
        finally:
            threading.stack_size(previous_stack)
            sys.setrecursionlimit(previous_limit)
    markdown, error = result[0]
    if error is not None:
        raise error
    return markdown


def _listed(value) -> tuple:
    """A ``strip``/``convert`` option (``None``, one name or several) as a tuple of names."""
    return () if not value else (value,) if isinstance(value, str) else tuple(value)


def _strip_excluded(options: dict, *, ignore_images: bool, include_links: bool) -> dict:
    """*options* with ``<img>`` (``ignore_images``) / ``<a>`` (not ``include_links``)
    rendered as their text alone."""
    excluded = [
        t for t, skip in (("img", ignore_images), ("a", not include_links)) if skip
    ]
    if not excluded:
        return options
    if options.get("convert"):  # markdownify forbids `strip` together with `convert`
        return {
            **options,
            "convert": [t for t in options["convert"] if t not in excluded],
        }
    strip = options.get("strip") or []
    return {
        **options,
        "strip": [*([strip] if isinstance(strip, str) else strip), *excluded],
    }


def _convert_html(
    converter: MarkdownConverter,
    html: str,
    *,
    clean: bool = True,
    include_links: bool = True,
    parser: str = DFLT_HTML_PARSER,
    text_escape=None,
) -> str:
    """Convert one HTML string to Markdown, dropping non-content tags first.

    ``text_escape`` is applied to the soup by :func:`_prepare_soup`, so it needs ``clean``
    (:func:`_check_text_escape`).

    With ``clean`` (the default) the soup goes through :func:`_prepare_soup` first,
    and a page nested too deeply for the recursion limit is retried
    (:func:`_convert_deep`).
    """
    soup = _parse_html(html, parser)
    if clean:
        _prepare_soup(
            soup,
            escape_line_start=not converter.options.get("escape_misc"),
            include_links=include_links,
            text_escape=text_escape,
            stripped=_listed(converter.options.get("strip")),
        )
        try:
            markdown = converter.convert_soup(soup)
        except RecursionError:  # very deeply nested page: retry with a higher limit
            markdown = _convert_deep(converter, soup)
    else:
        for tag in soup.find_all(NON_CONTENT_TAGS):
            tag.decompose()
        markdown = converter.convert_soup(soup)
    return _collapse_blank_runs(markdown).strip() + "\n"


def html_to_markdown_str(
    html: str | bytes,
    *,
    clean: bool = True,
    ignore_images: bool = False,
    include_links: bool = True,
    parser: str = DFLT_HTML_PARSER,
    text_escape=None,
    **markdownify_options,
) -> str:
    """Convert one HTML document to a clean Markdown string.

    The defaults are :data:`HTML_TO_MARKDOWN_DEFAULTS` (ATX headings, ``*``
    bullets, no underscore/asterisk escaping); the ``<head>``, scripts, styles
    and ``noscript`` blocks are dropped, and runs of blank lines are collapsed
    outside fenced code.

    With ``clean`` (the default) the shapes ``markdownify`` renders badly are
    fixed first: permalink anchors (Sphinx ``headerlink``, MkDocs ``toclink``,
    ...) are dropped, single-child wrapper chains unwrapped, source whitespace
    collapsed outside ``<pre>``, text that would open a list, heading, quote or
    rule at a line start escaped, and a page nested too deeply for the
    recursion limit retried in a big-stack thread. ``clean=False`` converts the
    soup as parsed.

    Unlike :func:`scraped.html_to_markdown`, the input is always taken as HTML
    text: a file path or directory is not read, and bytes that are not UTF-8
    raise ``UnicodeDecodeError`` rather than being skipped.

    :param html: The HTML, as ``str`` or UTF-8 ``bytes``.
    :param clean: Run the cleaning passes above (default ``True``).
    :param ignore_images: Drop images (default ``False``: kept).
    :param include_links: Keep hyperlinks (``False`` keeps the link text only).
    :param parser: The BeautifulSoup parser (:data:`DFLT_HTML_PARSER`, or ``"lxml"``).
    :param text_escape: ``str -> str``, how the text of the page is escaped (default
        ``None``: markdownify's own, i.e. none unless ``escape_misc`` is set). It runs
        on each text node outside ``pre``, ``code``, ``kbd`` and ``samp`` of the tree
        actually converted, so what the page merely *displays* (``<script>``,
        ``[x](javascript:..)``) stays literal text. Use :func:`narrow_text_escape` to
        escape only ``\\ < > [ ] & ~`` and the backtick, where ``escape_misc`` would also
        escape ``= + | -`` in plain prose. Needs ``clean=True``; not together with
        ``escape_misc``.
    :param markdownify_options: ``markdownify.MarkdownConverter`` options
        overriding the defaults. Unknown names raise ``TypeError``.

    >>> html_to_markdown_str("<ul><li>a</li><li>b</li></ul>")
    '* a\\n* b\\n'
    >>> html_to_markdown_str(b"<h2>T</h2>", heading_style="UNDERLINED")
    'T\\n-\\n'
    >>> html_to_markdown_str('<h2>Usage<a class="headerlink" href="#usage">¶</a></h2>')
    '## Usage\\n'
    >>> html_to_markdown_str("<p>a <a href='u'>c</a></p>", include_links=False)
    'a c\\n'
    >>> html_to_markdown_str("<p>x = [y] &lt;b&gt;</p><pre>[z]</pre>", text_escape=narrow_text_escape)
    'x = \\\\[y\\\\] \\\\<b\\\\>\\n\\n```\\n[z]\\n```\\n'
    """
    if isinstance(html, bytes):
        html = html.decode()
    if not isinstance(html, str):
        raise TypeError(f"html must be str or bytes, not {type(html).__name__}")
    options = _strip_excluded(
        _resolve_markdownify_options(markdownify_options),
        ignore_images=ignore_images,
        include_links=include_links,
    )
    _check_text_escape(text_escape, options, clean)
    return _convert_html(
        _make_converter(**options),
        html,
        clean=clean,
        include_links=include_links,
        parser=parser,
        text_escape=text_escape,
    )
