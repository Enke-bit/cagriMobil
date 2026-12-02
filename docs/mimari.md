# Mimari

## Katmanlar

```
tarayıcı (mobil)
   │  HTML (sunucuda render) + /m/api/* JSON
   ▼
mobile blueprint  ── sayfa, manifest, sw.js, ikon
   │  delege (import)
   ▼
main.db_report  /  main.randevu_report      ← ana uygulama, tek doğruluk kaynağı
   │
   ▼
MySQL (çağrı)  ·  SQL Server (randevu)
```

Mobil katman **kendi sorgusunu yazmaz**. Bu bilinçli bir karardır: aynı sayı
iki yerde hesaplanırsa masaüstü ile mobil zamanla ayrışır.

## Veri akışı

```
panel:      /m/api/panel           → db_report.get_panel_data / refresh_panel_for_range
operatör:   /m/api/operator-stats  → db_report.operator_stats(user, "all", …)
canlı:      /m/api/last-report     → db_report.last_report (özetlenmiş)
randevu:    /m/api/randevu         → randevu_report.randevu_panel
durum:      /m/api/status          → connection_summary (çağrı + randevu)
```

Her uç, ana uygulamanın `hasData / connected / reason` sözleşmesini korur.
Hata durumunda istemciye **traceback gitmez**; yalnız kısa neden döner.

## Mobil için küçültme

`data._mobile_view()` panoyu kırpar: operatörler 24, doktor/bölüm adları 12,
ısı haritası 14 gün, seriler 48 nokta. Tam veri sunucuda kalır. Amaç: mobil
veri paketini küçük tutmak, ölçüm kaybı olmadan.

## Kimlik

- Ana uygulamanın oturum çerezi (`HttpOnly`, `SameSite=Lax`)
- Mobil katman kendi giriş formunu **tutmaz**; `/m/login` ana uygulamaya
  yönlendirir
- Çıkış da ana uygulamanın `/logout` ucuna gider (bağlantı temizliği orada)
- Önizleme modu (`MOBILE_PREVIEW=1`) oturum istemez ama **veri de vermez**

## Neden React Native / Flutter değil

Ölçütler:

| Ölçüt | Flask mobil katman | React Native |
|---|---|---|
| Yeni kod tabanı | yok (blueprint) | var |
| Kimlik | mevcut çerez | token + CORS + yenileme akışı |
| İş mantığı | sunucuda, tek yerde | sunucuda kalır, arayüz yeniden yazılır |
| Dağıtım | tek Flask süreci | APK/IPA + mağaza süreçleri |
| Bu kapsamda ek yetenek | — | yok (push/arka plan/biyometri istenmedi) |

Native kabuğun gerçekten kazandırdığı durumlar (push, arka plan senkronizasyonu,
biyometri, kamera, mağaza vitrini) kapsama girerse karar yeniden değerlendirilir.
O gün işi kolaylaştırmak için veri uçları `/m/api/*` altında izole tutulmuştur;
ileride `/api/v1` katmanına taşınabilir.

## Dosya sorumlulukları

| Dosya | Sorumluluk |
|---|---|
| `mobile/routes.py` | HTTP sözleşmesi: sayfalar, JSON uçları, manifest, SW |
| `mobile/data.py` | ana uygulama köprüsü + mobil görünüm kırpma |
| `mobile/config.py` | ortam değişkenleri, önbellek adı |
| `mobile/templates/mobile/*` | sunucu render, tek iskelet (`base.html`) |
| `mobile/static/mobile/js/mobile.js` | çizim, dönem seçimi, SW kaydı, kurulum UX |
| `tools/make_icons.py` | ikon üretimi (tek kaynak) |

## Bilinen sınırlar

- Çevrimdışıyken **veri yoktur**; yalnız kabuk ve `offline` sayfası açılır.
- Isı haritası 24 sütun sabittir; çok dar ekranda yatay kaydırma gerekir.
- Excel indirme ana uygulamanın ucunu kullanır; mobilde dosya üretilmez.
- Önizleme modu üretim için değildir (oturum kontrolü yoktur).
