"""`hidden` özniteliğinin CSS tarafından ezilmediğini doğrular.

Regresyon: `.banner { display: flex }` gibi bir kural, tarayıcının
`[hidden] { display: none }` kuralını ezerse çevrimdışı şerit her zaman
görünür kalır (geliştirme sırasında tam olarak bu oldu).
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = ROOT / "mobile" / "static" / "mobile" / "css" / "mobile.css"


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def test_hidden_attribute_wins_over_class_display():
    css = _strip_comments(CSS.read_text(encoding="utf-8"))
    match = re.search(r"\[hidden\]\s*\{([^}]*)\}", css)
    assert match, "[hidden] kuralı bulunamadı"
    body = match.group(1)
    assert "display" in body
    assert "none" in body
    assert "!important" in body
