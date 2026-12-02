"""Veri erişimi — ana uygulamaya delege eden ince katman.

Bu modül **kendi SQL'ini yazmaz**. Ana uygulama aynı süreçte yüklüyse
(`main.db_report` / `main.randevu_report` içe aktarılabilir) okuma işini
oraya devreder; böylece mobil ekran ile masaüstü ekranı aynı sayıyı gösterir.

Ana uygulama yoksa (tek başına önizleme) veri üretilmez: her uç, ana
uygulamanın kendi sözleşmesindeki "veri yok" yanıtını döner. Örnek sayı,
sahte isim veya uydurma grafik **üretilmez**.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

#: Ana uygulamanın "veri yok" nedeni (masaüstü sözleşmesiyle aynı üslup).
NO_DATA_REASON = (
    "Henüz veri yok. Masaüstü uygulamasında Veritabanı Bağlantı sayfasından "
    "bağlanıp rapor çekin."
)
PREVIEW_REASON = (
    "Önizleme modu: bu katman ana uygulamaya bağlı değil. Gerçek sayılar için "
    "blueprint'i ana uygulamaya kaydedin (bkz. docs/kurulum.md)."
)


@dataclass(frozen=True)
class Provider:
    """Ana uygulama köprüsü."""

    available: bool
    missing: str | None = None

    # --- kimlik ---------------------------------------------------------
    def session_user(self) -> str | None:
        """Mevcut oturumun kullanıcısı (ana uygulamanın çerez oturumu)."""
        if not self.available:
            return None
        from flask import session

        return session.get("user")

    # --- bağlantı durumu ------------------------------------------------
    def status(self) -> dict[str, Any]:
        user = self.session_user()
        if not self.available or not user:
            return {"connected": False, "randevuConnected": False,
                    "reason": PREVIEW_REASON if not self.available else "Oturum yok."}
        from main import db_report, randevu_report

        cagri = db_report.connection_summary(user)
        randevu = randevu_report.connection_summary(user)
        return {
            "connected": bool(cagri.get("connected")),
            "randevuConnected": bool(randevu.get("connected")),
            "cagri": _public(cagri),
            "randevu": _public(randevu),
        }

    # --- çağrı panosu ---------------------------------------------------
    def panel(self, baslangic: str | None = None,
              bitis: str | None = None) -> dict[str, Any]:
        user = self.session_user()
        payload = self._call(
            lambda: _panel(user, baslangic, bitis),
            user=user,
        )
        return payload

    # --- operatör özeti -------------------------------------------------
    def operator_stats(self, extension: str = "all",
                       baslangic: str | None = None,
                       bitis: str | None = None) -> dict[str, Any]:
        user = self.session_user()
        if not self.available or not user:
            return _no_data(PREVIEW_REASON if not self.available
                            else "Oturum yok.")
        from main import db_report

        def run() -> dict[str, Any]:
            return db_report.operator_stats(
                user, extension or "all",
                baslangic=baslangic or None, bitis=bitis or None,
            )

        return self._call(run, user=user)

    # --- son canlı rapor ------------------------------------------------
    def last_report_summary(self) -> dict[str, Any]:
        user = self.session_user()
        if not self.available or not user:
            return _no_data(PREVIEW_REASON if not self.available
                            else "Oturum yok.")
        from main import db_report

        def run() -> dict[str, Any]:
            report = db_report.last_report(user)
            if not report:
                return _no_data(NO_DATA_REASON)
            return {
                "hasData": True,
                "generatedLabel": report.get("generatedLabel"),
                "range": report.get("range"),
                "kpi": report.get("kpi") or {},
                "stats": report.get("statBoxes") or report.get("stats") or [],
                "chartCount": len(report.get("charts") or []),
                "tableCount": len(report.get("tables") or []),
                "charts": _chart_titles(report.get("charts") or []),
                "hasReport": True,
            }

        return self._call(run, user=user)

    # --- randevu --------------------------------------------------------
    def randevu_panel(self) -> dict[str, Any]:
        user = self.session_user()
        if not self.available or not user:
            return _no_data(PREVIEW_REASON if not self.available
                            else "Oturum yok.")
        from main import randevu_report

        def run() -> dict[str, Any]:
            panel = randevu_report.randevu_panel(user)
            if not panel:
                return _no_data(
                    "Randevu veritabanına bağlı değilsiniz — masaüstünde "
                    "Randevu Veritabanı Raporu panelinden bağlanın."
                )
            return {"hasData": True, **_mobile_view(panel)}

        return self._call(run, user=user)

    # --- ortak ----------------------------------------------------------
    def _call(self, fn: Callable[[], dict[str, Any]],
              user: str | None) -> dict[str, Any]:
        if not self.available:
            return _no_data(PREVIEW_REASON)
        if not user:
            return _no_data("Oturum bulunamadı. Lütfen yeniden giriş yapın.")
        try:
            result = fn()
        except Exception as exc:  # noqa: BLE001 — sözleşme: her zaman JSON
            # Ham traceback istemciye gitmez; yalnızca kısa neden.
            return _no_data(_short(exc))
        if not result:
            return _no_data(NO_DATA_REASON)
        return result


# ---------------------------------------------------------------------------
# Ana uygulama köprüsü
# ---------------------------------------------------------------------------

def _load_provider() -> Provider:
    try:
        import main.db_report  # noqa: F401
        import main.randevu_report  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        return Provider(available=False, missing=f"{type(exc).__name__}: {exc}")
    return Provider(available=True)


PROVIDER = _load_provider()


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def _no_data(reason: str) -> dict[str, Any]:
    return {"hasData": False, "connected": False, "reason": reason}


def _short(exc: Exception, limit: int = 180) -> str:
    text = " ".join(str(exc).split())
    return text[:limit] if text else type(exc).__name__


def _public(summary: dict[str, Any]) -> dict[str, Any]:
    """Bağlantı özetinden yalnızca gösterilebilir alanlar (parola yok)."""
    keys = ("connected", "host", "port", "database", "user", "auth", "driver")
    return {k: summary.get(k) for k in keys if k in summary}


def _panel(user: str, baslangic: str | None,
           bitis: str | None) -> dict[str, Any]:
    from main import db_report

    if baslangic or bitis:
        panel, error = db_report.refresh_panel_for_range(user, baslangic, bitis)
        if panel is None:
            panel = db_report.rebuild_panel(user, baslangic, bitis)
        if panel is None:
            return _no_data(error or NO_DATA_REASON)
        out = {"hasData": True, **_mobile_view(panel)}
        if error:
            out["note"] = _short(Exception(error))
        return out

    panel = db_report.get_panel_data(user)
    if not panel:
        reason = NO_DATA_REASON
        if not db_report.has_credentials(user):
            reason = ("Veritabanı bağlantısı kurulmamış. Masaüstünde "
                      "Veritabanı Bağlantı sayfasından bağlanın.")
        return _no_data(reason)
    return {"hasData": True, **_mobile_view(panel)}


def _chart_titles(charts: list[dict[str, Any]]) -> list[str]:
    return [str(c.get("title") or "") for c in charts if c.get("title")][:20]


def _mobile_view(panel: dict[str, Any]) -> dict[str, Any]:
    """Panoyu mobil için küçült: grafik/tablo listelerini sınırla.

    Tam veri sunucuda kalır; istemciye yalnızca ekranda çizilecek kadar
    satır gider (token/bant genişliği).
    """
    kpi = panel.get("kpi") or {}
    operators = panel.get("operators") or []
    return {
        "kpi": {
            "total": kpi.get("total", 0),
            "answered": kpi.get("answered", 0),
            "missed": kpi.get("missed", 0),
            "avgSeconds": kpi.get("avgSeconds", 0),
        },
        "hourly": _series(panel.get("hourly")),
        "daily": _series(panel.get("daily")),
        "heatmap": _heatmap(panel.get("heatmap")),
        "operators": [
            {
                "name": op.get("name") or "",
                "extension": str(op.get("extension") or ""),
                "total": op.get("total", 0),
                "answered": op.get("answered", 0),
                "missed": op.get("missed", 0),
            }
            for op in operators[:24]
        ],
        "operatorCount": len(operators),
        "doctors": [str(d.get("name") or "") for d in (panel.get("doctors") or [])[:12]],
        "departments": [str(d.get("name") or "") for d in (panel.get("departments") or [])[:12]],
        "range": panel.get("range") or {},
        "note": panel.get("refreshNote"),
    }


def _series(value: Any) -> dict[str, list]:
    if not isinstance(value, dict):
        return {"labels": [], "data": []}
    return {
        "labels": list(value.get("labels") or [])[:48],
        "data": list(value.get("data") or [])[:48],
    }


def _heatmap(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    days = value.get("days") or []
    return {
        "max": value.get("max") or 0,
        "total": value.get("total") or 0,
        "days": [
            {"day": d.get("day"), "counts": list(d.get("counts") or [])[:24]}
            for d in days[:14]
        ],
    }
