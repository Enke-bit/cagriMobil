"""MedicalPoint Çağrı — mobil PWA blueprint'i.

Kullanım (ana uygulama içinde, tek satır)::

    from mobile import mobile
    app.register_blueprint(mobile)

Blueprint kendi `url_prefix`'ini taşır (`/m`, `MOBILE_URL_PREFIX` ile
değiştirilebilir) ve statiklerini `/m/static/...` altından sunar. Yalnızca
görüntüleme katmanıdır: veriyi ana uygulamanın kendi motorlarından
(`main.db_report`, `main.randevu_report`) okur. Bu katman hiçbir tabloya
yazmaz, hiçbir kimlik bilgisini saklamaz.
"""

from __future__ import annotations

from flask import Blueprint

from .config import load_settings

__all__ = ["mobile", "settings"]

settings = load_settings()

#: Uygulamaya kaydedilecek blueprint.
mobile = Blueprint(
    "mobile",
    __name__,
    url_prefix=settings.url_prefix,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static",
)

from . import routes as _routes  # noqa: E402,F401  (rota kaydı için gerekli)
