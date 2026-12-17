"""Read-only web access for the free local brain (Claude has its own web search).

search_web: DuckDuckGo's plain HTML results page (no key needed).
fetch_page: download a public page and return its readable text.
Both only GET public internet addresses: never this PC, the home router or other
devices on the home network.
"""
from __future__ import annotations

import ipaddress
import re
import socket
import urllib.parse
import urllib.request
from html import unescape
from html.parser import HTMLParser

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BRAVO/1.0"
MAX_BYTES = 2_000_000
MAX_TEXT = 12_000


def _public(url: str) -> str:
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("only http(s) web addresses")
    for info in socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80)):
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise PermissionError("that address is on this PC or the home network; only public sites")
    return url


def _get(url: str, data: bytes | None = None) -> tuple[str, str]:
    req = urllib.request.Request(_public(url), data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310 - checked above
        final = r.geturl()
        _public(final)  # a redirect must not lead into the home network either
        ctype = r.headers.get("Content-Type", "")
        raw = r.read(MAX_BYTES)
    charset = re.search(r"charset=([\w-]+)", ctype)
    return raw.decode(charset.group(1) if charset else "utf-8", "replace"), ctype


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer", "form"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"}

    def __init__(self) -> None:
        super().__init__()
        self.out: list[str] = []
        self.skip = 0
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def page_text(html: str) -> str:
    p = _Text()
    p.feed(html)
    text = re.sub(r"[ \t\r\f\v]+", " ", "".join(p.out))
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return (f"# {p.title.strip()}\n\n" if p.title.strip() else "") + text


def parse_ddg(html: str, limit: int = 8) -> list[dict]:
    results = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a[^>]+class="result__a"|$)',
                         html, re.S):
        href, title, rest = m.groups()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(unescape(href)).query)
        url = q.get("uddg", [unescape(href)])[0]
        snip = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', rest, re.S)
        clean = lambda s: unescape(re.sub(r"<[^>]+>", "", s)).strip()  # noqa: E731
        results.append({"title": clean(title), "url": url, "snippet": clean(snip.group(1)) if snip else ""})
        if len(results) >= limit:
            break
    return results


def search_web(ctx, a: dict) -> str:  # noqa: ANN001 - ToolContext (import cycle)
    query = str(a.get("query", "")).strip()
    if not query:
        return "Give a search query."
    html, _ = _get("https://html.duckduckgo.com/html/", urllib.parse.urlencode({"q": query}).encode())
    hits = parse_ddg(html, int(a.get("limit") or 8))
    if not hits:
        return "No results (or the search page changed). Try other words, or fetch_page a site you know."
    return "\n\n".join(f"{i}. {h['title']}\n{h['url']}\n{h['snippet']}" for i, h in enumerate(hits, 1))


def fetch_page(ctx, a: dict) -> str:  # noqa: ANN001
    html, ctype = _get(str(a.get("url", "")).strip())
    text = page_text(html) if "html" in ctype or "<html" in html[:500].lower() else html
    return text[:MAX_TEXT] + ("\n…(cut)" if len(text) > MAX_TEXT else "")
