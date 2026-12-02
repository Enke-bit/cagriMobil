"""Ana uygulama ile entegrasyon köprüsü (geliştirme/doğrulama içindir).

Projeyi import eder, blueprint'i kaydeder ve **veritabanına hiç bağlanmadan**
`/m/api/health` ile köprünün kurulduğunu doğrular.

Kullanım:
    python tools/check_host_integration.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
HOST = Path(os.getenv(
    "MP_HOST_PROJECT",
    r"C:\Users\ibrahim.puskullu\Desktop\MedicalPointCagriProject-main",
))

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HOST))

from flask import Flask  # noqa: E402


def build() -> Flask:
    """Ana uygulamanın fabrikasını kullanır; blueprint'i üstüne kaydeder."""
    from app import create_app as host_factory  # noqa: E402  (ana proje)

    app = host_factory()
    from mobile import mobile  # noqa: E402

    app.register_blueprint(mobile)
    return app


def main() -> int:
    if not HOST.exists():
        print(f"atlandı: ana proje bulunamadı -> {HOST}")
        return 2

    app = build()
    rules = sorted(str(r) for r in app.url_map.iter_rules() if "/m/" in str(r))
    print(f"ana proje: {HOST}")
    print(f"kayitli /m rotalari: {len(rules)}")
    for rule in rules:
        print("  ", rule)

    with app.test_client() as client:
        health = client.get("/m/api/health")
        payload = health.get_json()
        print(f"\n/m/api/health -> {health.status_code} {payload}")

        if not payload.get("hostAvailable"):
            print("HATA: köprü kurulmadı")
            return 1

        # Veritabanına bağlı değilken: sayfa açılmalı ama veri olmamalı.
        dashboard = client.get("/m/dashboard")
        print(f"/m/dashboard -> {dashboard.status_code} "
              f"({len(dashboard.data):,} bayt)")

        panel = client.get("/m/api/panel")
        body = panel.get_json()
        print(f"/m/api/panel -> {panel.status_code} hasData={body.get('hasData')}")
        print(f"  reason: {body.get('reason')}")

        if panel.status_code not in (200, 401):
            print("HATA: beklenmeyen durum kodu")
            return 1

    print("\nsonuç: entegrasyon doğrulandı (veritabanına bağlanılmadı)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
