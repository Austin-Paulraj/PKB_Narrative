"""Parse Markdown links, wikilinks, aliases, and URLs."""

from __future__ import annotations

import re
from dataclasses import dataclass

WIKI = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
URL = re.compile(r"https?://[^\s)>\]]+")


@dataclass(frozen=True)
class FoundLink:
    raw: str
    link_type: str
    target: str
    label: str


def parse_links(text: str) -> list[FoundLink]:
    found: list[FoundLink] = []
    seen: set[tuple[str, str]] = set()
    for match in WIKI.finditer(text):
        target = match.group(1).strip()
        key = ("wikilink", target)
        if key in seen:
            continue
        seen.add(key)
        found.append(FoundLink(match.group(0), "wikilink", target, target))
    for match in MD_LINK.finditer(text):
        target = match.group(2).strip()
        key = ("markdown", target)
        if key in seen:
            continue
        seen.add(key)
        link_type = "url" if target.startswith(("http://", "https://")) else "markdown"
        found.append(FoundLink(match.group(0), link_type, target, match.group(1).strip()))
    for match in URL.finditer(text):
        target = match.group(0)
        key = ("url", target)
        if key in seen:
            continue
        seen.add(key)
        found.append(FoundLink(target, "url", target, target))
    return found
