"""Mobil PWA rotaları.

Sayfalar sunucuda render edilir (hızlı ilk boyama, JS yoksa da okunur), veri
`/m/api/*` uçlarından JSON olarak gelir. Tüm HTML yanıtları `no-store`'dur:
oturum bilgisi içeren bir sayfa hiçbir ara önbellekte kalmaz. Önbellekleme
yalnızca service worker'ın statik varlık sözleşmesinde vardır.
"""

from __future__ import annotations

from flask import (
    Blueprint,
    Response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask import jsonify

from . import mobile, settings
from .data import PROVIDER

#: Alt gezinme (tek kaynak: şablon da buradan beslenir).
NAV_ITEMS = [
    {"key": "dashboard", "label": "Çağrı", "icon": "call", "path": "mobile.dashboard"},
    {"key": "canli", "label": "Canlı", "icon": "live", "path": "mobile.canli"},
    {"key": "operatorler", "label": "Operatör", "icon": "people", "path": "mobile.operatorler"},
    {"key": "randevu", "label": "Randevu", "icon": "calendar", "path": "mobile.randevu"},
    {"key": "ayarlar", "label": "Ayarlar", "icon": "settings", "path": "mobile.ayarlar"},
]


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def _host_login_url() -> str:
    """Ana uygulamanın giriş adresi (auth blueprint varsa onu kullan)."""
    try:
        return url_for("auth.login")
    except Exception:  # noqa: BLE001 — tek başına önizlemede auth yok
        return "/"


def _current_user() -> str | None:
    if settings.preview:
        return session.get("mobile_preview_user") or "önizleme"
    return session.get("user")


def _require_login() -> Response | None:
    """Oturum yoksa ana uygulamanın giriş ekranına gönder."""
    if _current_user():
        return None
    return redirect(_host_login_url())


def _no_store(response: Response) -> Response:
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


def _page(template: str, active: str, **context):
    response = render_template(
        "mobile/base.html" if template == "base" else f"mobile/{template}.html",
        active=active,
        nav_items=NAV_ITEMS,
        preview=settings.preview,
        user=_current_user(),
        asset_version=settings.asset_version,
        **context,
    )
    return _no_store(Response(response))


# ---------------------------------------------------------------------------
# Sayfalar
# ---------------------------------------------------------------------------

@mobile.get("/")
def index():
    home = _require_login()
    if home:
        return home
    return redirect(url_for("mobile.dashboard"))


@mobile.get("/dashboard")
def dashboard():
    home = _require_login()
    if home:
        return home
    return _page("dashboard", "dashboard", title="Çağrı Paneli",
                 subtitle="Günlük çağrı özeti")


@mobile.get("/canli")
def canli():
    home = _require_login()
    if home:
        return home
    return _page("canli", "canli", title="Canlı Veriler",
                 subtitle="Son çekilen rapor")


@mobile.get("/operatorler")
def operatorler():
    home = _require_login()
    if home:
        return home
    return _page("operatorler", "operatorler", title="Operatörler",
                 subtitle="Bu ayın çağrı dağılımı")


@mobile.get("/randevu")
def randevu():
    home = _require_login()
    if home:
        return home
    return _page("randevu", "randevu", title="Randevu Analizi",
                 subtitle="Doktor ve bölüm dağılımı")


@mobile.get("/ayarlar")
def ayarlar():
    home = _require_login()
    if home:
        return home
    return _page("ayarlar", "ayarlar", title="Ayarlar",
                 subtitle="Bağlantı, kurulum ve oturum")


@mobile.get("/offline")
def offline():
    # Oturum kontrolü yok: çevrimdışıyken gösterilecek tek sayfa.
    return _page("offline", "offline", title="Çevrimdışı",
                 subtitle="Bağlantı bekleniyor")


@mobile.get("/login")
def login():
    """Mobil katman kendi giriş formunu tutmaz; ana uygulamaya yönlendirir."""
    if _current_user():
        return redirect(url_for("mobile.dashboard"))
    return redirect(_host_login_url())


@mobile.get("/logout")
def logout():
    """Oturumu ana uygulama kapatır; mobil katman sadece yönlendirir."""
    try:
        host_logout = url_for("auth.logout")
    except Exception:  # noqa: BLE001
        host_logout = None
    if host_logout:
        return redirect(host_logout)
    if settings.preview:
        session.pop("mobile_preview_user", None)
        return redirect(url_for("mobile.index"))
    return redirect(_host_login_url())


# ---------------------------------------------------------------------------
# PWA varlıkları
# ---------------------------------------------------------------------------

@mobile.get("/manifest.webmanifest")
def manifest():
    """Manifest sunucuda üretilir: ikon yolları `url_for` ile kesinleşir."""
    payload = render_template("mobile/manifest.webmanifest",
                              asset_version=settings.asset_version,
                              url_prefix=settings.url_prefix)
    return _no_store(Response(payload, mimetype="application/manifest+json"))


@mobile.get("/sw.js")
def service_worker():
    """Service worker kök kapsam yerine `/m/` kapsamında çalışır."""
    payload = render_template("mobile/sw.js",
                              asset_version=settings.asset_version,
                              cache_name=settings.cache_name,
                              url_prefix=settings.url_prefix)
    response = Response(payload, mimetype="application/javascript")
    # SW dosyası asla uzun süre önbellekte kalmamalı: güncelleme anında görülsün.
    response.headers["Cache-Control"] = "no-cache, must-revalidate"
    response.headers["Service-Worker-Allowed"] = f"{settings.url_prefix}/"
    return response


# ---------------------------------------------------------------------------
# JSON uçları
# ---------------------------------------------------------------------------

@mobile.get("/api/status")
def api_status():
    if not _current_user():
        return jsonify({"success": False, "error": "Oturum bulunamadı."}), 401
    body = {"success": True, **PROVIDER.status(),
            "preview": settings.preview}
    return _no_store(jsonify(body))


@mobile.get("/api/panel")
def api_panel():
    if not _current_user():
        return jsonify({"success": False, "error": "Oturum bulunamadı."}), 401
    baslangic = (request.args.get("baslangic") or "").strip() or None
    bitis = (request.args.get("bitis") or "").strip() or None
    data = PROVIDER.panel(baslangic=baslangic, bitis=bitis)
    body = {"success": bool(data.get("hasData")), **data}
    return _no_store(jsonify(body))


@mobile.get("/api/operator-stats")
def api_operator_stats():
    if not _current_user():
        return jsonify({"success": False, "error": "Oturum bulunamadı."}), 401
    extension = (request.args.get("extension") or "all").strip() or "all"
    baslangic = (request.args.get("baslangic") or "").strip() or None
    bitis = (request.args.get("bitis") or "").strip() or None
    data = PROVIDER.operator_stats(extension=extension,
                                   baslangic=baslangic, bitis=bitis)
    body = {"success": bool(data.get("hasData")), **data}
    return _no_store(jsonify(body))


@mobile.get("/api/last-report")
def api_last_report():
    if not _current_user():
        return jsonify({"success": False, "error": "Oturum bulunamadı."}), 401
    data = PROVIDER.last_report_summary()
    body = {"success": bool(data.get("hasData")), **data}
    return _no_store(jsonify(body))


@mobile.get("/api/randevu")
def api_randevu():
    if not _current_user():
        return jsonify({"success": False, "error": "Oturum bulunamadı."}), 401
    data = PROVIDER.randevu_panel()
    body = {"success": bool(data.get("hasData")), **data}
    return _no_store(jsonify(body))


@mobile.get("/api/health")
def api_health():
    """Kurulum doğrulaması: katman ayakta mı, ana uygulama bağlı mı?"""
    return _no_store(jsonify({
        "ok": True,
        "preview": settings.preview,
        "hostAvailable": PROVIDER.available,
        "hostMissing": PROVIDER.missing,
        "assetVersion": settings.asset_version,
        "urlPrefix": settings.url_prefix,
    }))
