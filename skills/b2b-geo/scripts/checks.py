"""Local validation and public link handling."""

from __future__ import annotations

import ipaddress
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

Obj = dict[str, Any]


def require(ok: object, msg: str) -> None:
    if not ok:
        raise ValueError(msg)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def text(o: Obj, key: str) -> str:
    val = o.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"需要非空文字 {key}")
    return val.strip()


def string_list(values: object, label: str) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError(label + " 应为文字数组")
    return [s.strip() for s in values]


def obj(raw: object) -> Obj:
    if not isinstance(raw, dict):
        raise ValueError("需要 JSON 对象")
    return raw


def read(path: Path) -> Obj:
    return obj(json.loads(path.read_text(encoding="utf-8-sig")))


def normalized(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def match(name: str, s: str) -> bool:
    n = normalized(name)
    latin = n.isascii()
    regex = re.escape(n)
    if latin:
        regex = r"(?<![a-z0-9])" + regex + r"(?![a-z0-9])"
    return bool(re.search(regex, normalized(s)))


def host(url: str) -> str:
    u = urlsplit(url)
    h = (u.hostname or "").lower().rstrip(".")
    require(
        u.scheme in ("https", "http")
        and "." in h
        and not u.username
        and not u.password
        and not re.search(r"[\s\\\x00-\x1f]", url),
        "需要公开网页的完整 HTTP(S) 地址",
    )
    require(
        not re.search(r"(?i)(?:[?&])(?:token|access_token|key|api_key|signature|password|auth)=", url),
        "只使用公开链接，移除访问参数",
    )
    require(not h.endswith((".local", ".localhost", ".internal")), "不能填写内部地址")
    try:
        addr = ipaddress.ip_address(h)
    except ValueError:
        pass
    else:
        require(addr.is_global, "不能填写内部地址")
    return h.removeprefix("www.")
