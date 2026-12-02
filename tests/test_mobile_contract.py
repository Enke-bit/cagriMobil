"""Mobil katman sözleşme testleri.

Çalıştırma:
    MOBILE_PREVIEW=1 python -m pytest -q
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("MOBILE_PREVIEW", "1")

from app import create_app  # noqa: E402
from mobile import settings  # noqa: E402
from mobile.config import MobileSettings  # noqa: E402


@pytest.fixture()
def client():
    app = create_app(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_health_reports_layer_state(client):
    body = client.get("/m/api/health").get_json()
    assert body["ok"] is True
    assert body["urlPrefix"] == settings.url_prefix
    assert isinstance(body["hostAvailable"], bool)


def test_manifest_is_valid_and_scoped(client):
    response = client.get("/m/manifest.webmanifest")
    assert response.status_code == 200
    assert response.mimetype == "application/manifest+json"
    data = json.loads(response.get_data(as_text=True))
    assert data["scope"].startswith("/m")
    assert data["start_url"].startswith("/m/")
    assert data["display"] == "standalone"
    sizes = {icon["sizes"] for icon in data["icons"]}
    assert {"192x192", "512x512"} <= sizes
    assert any(icon.get("purpose") == "maskable" for icon in data["icons"])


def test_service_worker_is_served_with_scope_header(client):
    response = client.get("/m/sw.js")
    assert response.status_code == 200
    assert "javascript" in response.mimetype
    assert response.headers["Service-Worker-Allowed"] == "/m/"
    text = response.get_data(as_text=True)
    # Sözleşme: API ve yazma istekleri önbelleğe alınmaz.
    assert "/api/" in text
    assert 'request.method !== "GET"' in text
    assert settings.cache_name in text


def test_pages_render(client):
    for path in ("/m/dashboard", "/m/canli", "/m/operatorler",
                 "/m/randevu", "/m/ayarlar", "/m/offline"):
        response = client.get(path)
        assert response.status_code == 200, path


def test_dashboard_shows_no_invented_numbers(client):
    text = client.get("/m/dashboard").get_data(as_text=True)
    for key in ("total", "answered", "missed", "avg"):
        assert f'data-kpi="{key}">—' in text, key


def test_html_is_not_cacheable(client):
    response = client.get("/m/dashboard")
    assert "no-store" in response.headers["Cache-Control"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_preview_mode_returns_no_data_reason(client):
    body = client.get("/m/api/panel").get_json()
    assert body["hasData"] is False
    assert body["reason"]


def test_api_requires_session_when_not_preview(monkeypatch):
    app = create_app(TESTING=True)
    preview_off = MobileSettings(preview=False,
                                 asset_version=settings.asset_version,
                                 url_prefix=settings.url_prefix)
    monkeypatch.setattr("mobile.routes.settings", preview_off)
    with app.test_client() as test_client:
        response = test_client.get("/m/api/panel")
    assert response.status_code == 401


def test_icon_files_exist():
    icons = ROOT / "mobile" / "static" / "mobile" / "icons"
    for name in ("icon-192.png", "icon-512.png", "maskable-512.png",
                 "apple-touch-icon-180.png", "favicon-32.png"):
        path = icons / name
        assert path.exists(), name
        assert path.stat().st_size > 500, name
