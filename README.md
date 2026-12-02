# MedicalPoint Çağrı — Mobil PWA

MedicalPoint çağrı merkezi panelinin **mobil katmanı**. Kurulabilir bir PWA'dır
(Android ve iOS'ta "Ana ekrana ekle"), ama iş mantığı **tek yerde** kalır:
mevcut Flask uygulaması.

- Kendi SQL'ini yazmaz. Veriyi ana uygulamanın `main.db_report` /
  `main.randevu_report` motorlarından okur.
- Kendi giriş formunu tutmaz. Ana uygulamanın oturum çerezini kullanır.
- Hiçbir tabloya yazmaz, hiçbir kimlik bilgisini saklamaz.
- Ana uygulama yoksa **örnek sayı üretmez**: her ekran "veri yok" durumunu
  ve nedenini gösterir.

## Hızlı bakış

```
cagrıMobil/
├── app.py                     önizleme çalıştırıcısı (üretimde kullanılmaz)
├── mobile/                    Flask blueprint (url_prefix = /m)
│   ├── routes.py              sayfalar + /m/api/* + manifest + sw.js
│   ├── data.py                ana uygulamaya delege eden veri köprüsü
│   ├── config.py              ortam değişkenleri
│   ├── templates/mobile/      base, dashboard, canli, operatorler, randevu,
│   │                          ayarlar, offline, manifest, sw.js
│   └── static/mobile/         css, js, ikonlar
├── tools/make_icons.py        ikonları üretir (Pillow)
├── tests/                     sözleşme testleri (9)
└── docs/                      kurulum · mimari · önbellek sözleşmesi
```

## Hızlı deneme (ana uygulama olmadan)

```powershell
cd "C:\Users\ibrahim.puskullu\Desktop\cagrıMobil"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:MOBILE_PREVIEW = "1"
python app.py
# http://127.0.0.1:5010/m/dashboard
```

Bu modda arayüz, manifest ve service worker çalışır; **sayı görünmez**
(veri yok). Service worker yalnız `https` veya `localhost` üzerinde devreye
girer; `127.0.0.1` de güvenli bağlam sayılır.

## Ana uygulamaya bağlama (üretim)

Mevcut `MedicalPointCagriProject` içinde iki satır:

```python
# app.py
import sys
sys.path.insert(0, r"C:\Users\ibrahim.puskullu\Desktop\cagrıMobil")

from mobile import mobile          # noqa: E402
app.register_blueprint(mobile)     # /m altında açılır
```

Ayrıntı ve doğrulama: [docs/kurulum.md](docs/kurulum.md).

## Neden React Native değil

Arayüz zaten 43 adet `fetch('/api/...')` çağrısıyla JSON API tüketen bir tek
sayfa uygulaması. İş mantığının tamamı sunucuda Python. Ayrı bir RN istemcisi
ikinci bir kod tabanı, ikinci bir kimlik akışı (token + CORS) ve mağaza
süreçleri getirir; buna karşılık bu kapsamda (kurulabilir PWA, çevrimdışı
kabuk) ek bir yetenek kazandırmaz. Gerekçenin tamamı:
[docs/mimari.md](docs/mimari.md).

## Kapsam sınırları

| Var | Yok |
|---|---|
| Kurulabilir PWA, ana ekran kısayolları | App Store / Play Store paketi |
| Çevrimdışı kabuk + `offline` sayfası | Çevrimdışı veri (hasta/randevu cihazda tutulmaz) |
| Statik varlık önbelleği (sürüm anahtarlı) | API yanıtı önbelleği |
| Oturum durumuna göre 4 sekme | Yeni yetki seviyesi / yeni rol |
| Excel indirme bağlantısı (ana uygulama ucu) | Mobilde Excel üretimi |
"#cagriMobil" 
