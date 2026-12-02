# Kurulum

## 1. Gereksinimler

- Python 3.12 (ana uygulamayla aynı)
- Flask 3.x
- Entegrasyonda ek gereksinim yok: SQLAlchemy/PyMySQL/pyodbc ana projeden gelir
- İkon üretimi (yalnız bir kez): Pillow

## 2. Önizleme modu (izole)

```powershell
cd "C:\Users\ibrahim.puskullu\Desktop\cagrıMobil"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:MOBILE_PREVIEW = "1"
python app.py
```

`http://127.0.0.1:5010/m/dashboard` açılır. Önizlemede:

- sayı üretilmez, her ekran "veri yok" ve nedenini gösterir
- oturum gerekmez; bu mod yalnız arayüz doğrulaması içindir
- servis çalışanı `localhost`/`127.0.0.1` üzerinde kayıt olur

## 3. Ana uygulamaya kaydetme

`MedicalPointCagriProject-main/app.py` içindeki `create_app()` fonksiyonuna:

```python
def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    import sys
    sys.path.insert(0, r"C:\Users\ibrahim.puskullu\Desktop\cagrıMobil")
    from mobile import mobile
    app.register_blueprint(mobile)

    from auth import auth
    app.register_blueprint(auth)

    from main import main
    app.register_blueprint(main)

    return app
```

Kaydettikten sonra `http://<sunucu>/m/dashboard` aynı oturumla açılır.
Doğrulama:

```powershell
curl.exe http://127.0.0.1:5000/m/api/health
# {"ok":true,"preview":false,"hostAvailable":true,...}
```

`hostAvailable: false` ise ana uygulama aynı süreçte değildir: `sys.path`
eklemesini ve `register_blueprint` çağrısını kontrol edin.

## 4. Ortam değişkenleri

| Değişken | Varsayılan | Anlamı |
|---|---|---|
| `MOBILE_PREVIEW` | `false` | `true`: oturum istemeden arayüz önizlemesi (üretimde kapalı) |
| `MOBILE_URL_PREFIX` | `/m` | Blueprint öneki |
| `MOBILE_ASSET_VERSION` | `1` | Statik varlık ve SW önbellek sürümü |
| `MOBILE_HOST` / `MOBILE_PORT` | `127.0.0.1` / `5010` | Yalnız önizleme çalıştırıcısı |

## 5. HTTPS şartı

Service worker ve "Uygulamayı yükle" istemi **güvenli bağlam** ister:

- `https://...` → tam PWA
- `http://localhost` / `http://127.0.0.1` → geliştirmede tam PWA
- `http://10.x.x.x` (iç ağ) → SW kayıt olmaz; yalnız "Ana ekrana ekle"
  kısayolu çalışır, çevrimdışı kabuk devre dışıdır

İç ağda kalınacaksa beklentiyi buna göre kurun. Ayrıntı:
[onbellek-sozlesmesi.md](onbellek-sozlesmesi.md).

## 6. Sürüm yükseltme

1. `MOBILE_ASSET_VERSION` değerini artırın (ör. `1` → `2`).
2. Uygulamayı yeniden başlatın.
3. Kullanıcı bir sonraki açılışta "Yeni sürüm hazır" bildirimi görür ve
   onayladığında service worker devralır, eski önbellek silinir.

## 7. Testler

```powershell
$env:MOBILE_PREVIEW = "1"
python -m pytest -q
```

Kapsanan sözleşmeler: manifest geçerliliği, service worker kapsam başlığı,
API/yazma isteklerinin önbelleğe alınmaması, HTML'in `no-store` olması,
önizlemede sayı üretilmemesi, oturumsuz API'nin 401 dönmesi, ikon dosyaları.
