"""Tek başına önizleme çalıştırıcısı.

Bu dosya **geliştirme/önizleme** içindir: mobil katmanı ana uygulama olmadan
ayağa kaldırır, böylece arayüz, manifest ve service worker denenebilir. Veri
üretilmez; her ekran "veri yok" durumunu gösterir.

Üretimde bu dosya kullanılmaz. Üretimde blueprint ana uygulamaya eklenir::

    from mobile import mobile
    app.register_blueprint(mobile)
"""

from __future__ import annotations

import os
import secrets

from flask import Flask, redirect

from mobile import mobile, settings


def create_app(**overrides) -> Flask:
    app = Flask(__name__)

    # Önizleme oturumu: sır her süreçte yeniden üretilir, diske yazılmaz.
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    )
    app.config.update(overrides)

    app.register_blueprint(mobile)

    @app.get("/")
    def _root():
        return redirect(mobile.url_prefix + "/")

    return app


app = create_app()


if __name__ == "__main__":
    if not settings.preview:
        print("Uyarı: MOBILE_PREVIEW kapalı. Önizlemede açık olması önerilir "
              "(aksi halde oturum yoksa giriş ekranına yönlendirilir).")
    app.run(
        host=os.getenv("MOBILE_HOST", "127.0.0.1"),
        port=int(os.getenv("MOBILE_PORT", "5010")),
        debug=os.getenv("MOBILE_DEBUG", "false").lower() == "true",
        use_reloader=False,
    )
