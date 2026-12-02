"""Mobil PWA katmanı için yapılandırma.

Tüm değerler ortam değişkeninden okunur; hiçbir dosya yazılmaz, hiçbir sır
varsayılan olarak gömülmez. Ana uygulamaya bağlandığında bu katman kendi
ayarlarını dayatmaz: oturum çerez ayarları ana uygulamanın `Config` sınıfından
gelir, burada yalnızca mobil katmana özgü seçenekler tutulur.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class MobileSettings:
    """Mobil katman ayarları."""

    # Ana uygulama yokken (tek başına önizleme) yalnızca arayüz gösterilir;
    # hiçbir sayı üretilmez. Bu bilinçli bir kısıttır, örnek veri yoktur.
    preview: bool
    # Üretilen varlıkların (?v=) ve service worker önbelleğinin sürümü.
    asset_version: str
    # PWA'nın kapsamı: /m
    url_prefix: str

    @property
    def cache_name(self) -> str:
        return f"mp-mobile-{self.asset_version}"


def load_settings() -> MobileSettings:
    return MobileSettings(
        preview=_flag("MOBILE_PREVIEW", False),
        asset_version=os.getenv("MOBILE_ASSET_VERSION", "1"),
        url_prefix=os.getenv("MOBILE_URL_PREFIX", "/m").rstrip("/") or "/m",
    )
