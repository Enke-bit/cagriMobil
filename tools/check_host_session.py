"""Ana uygulama + oturum ile mobil katmanı doğrular (veritabanına bağlanmaz).

Oturum çerezine bir kullanıcı adı yazar, sonra her mobil sayfayı ve ucu
çağırır. Amaç: gerçek ana uygulama sözleşmesiyle (hasData/connected/reason)
uyumun bozulmadığını görmek.

Kullanım:
    python tools/check_host_session.py
"""

from __future__ import annotations

import json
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

from app import create_app as host_factory  # noqa: E402  (ana proje)
from mobile import mobile  # noqa: E402

USER = os.getenv("MP_TEST_USER", "admin")


def main() -> int:
    app = host_factory()
    app.register_blueprint(mobile)

    with app.test_client() as client:
        with client.session_transaction() as session:
            session["user"] = USER

        print(f"oturum kullanıcısı: {USER}\n")

        for path in ("/m/dashboard", "/m/canli", "/m/operatorler",
                     "/m/randevu", "/m/ayarlar", "/m/offline"):
            response = client.get(path)
            print(f"{path:<18} {response.status_code}  "
                  f"{len(response.data):>6,} bayt  "
                  f"cache={response.headers.get('Cache-Control')}")

        print()
        for path in ("/m/api/status", "/m/api/panel", "/m/api/operator-stats",
                     "/m/api/last-report", "/m/api/randevu"):
            response = client.get(path)
            body = response.get_json() or {}
            summary = {
                "status": response.status_code,
                "hasData": body.get("hasData"),
                "connected": body.get("connected"),
                "reason": (body.get("reason") or body.get("error") or "")[:90],
            }
            print(f"{path:<26} {json.dumps(summary, ensure_ascii=False)}")

    print("\nnot: hiçbir veritabanı bağlantısı kurulmadı.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
