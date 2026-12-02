# Önbellek sözleşmesi

Bu dosya, service worker'ın neyi **saklayabileceğini** ve neyi
**saklayamayacağını** tanımlar. Kural: istemci cihazda hasta/randevu verisi
kalıcı olarak tutulmaz.

| İçerik | Yol | Strateji | Önbellekte? |
|---|---|---|---|
| HTML sayfaları | `/m/dashboard`, `/m/canli`, … | ağ (`no-store` başlık) | Hayır |
| API yanıtları | `/m/api/*` | ağ | Hayır |
| Yazma istekleri | tüm `POST`/`PUT`/`PATCH`/`DELETE` | ağ | Hayır |
| Excel indirme | `/api/live/db/report/excel` (ana uygulama) | ağ | Hayır |
| CSS / JS | `/m/static/mobile/**` | önce önbellek | Evet (sürümlü) |
| İkonlar | `/m/static/mobile/icons/**` | önce önbellek | Evet (sürümlü) |
| Çevrimdışı kabuk | `/m/offline` | ön yükleme | Evet |
| Dış kaynaklar (CDN) | — | dokunulmaz | — (kullanılmıyor) |

## Neden API önbelleğe alınmıyor

- Yanıtlar hasta adı, telefonu ve randevu kaydı içerir. Ortak kullanılan bir
  cihazda `Cache Storage` üzerinden okunabilir hale gelirdi.
- Oturum sunucu belleğinde, kullanıcı adına göre tutulur. Önbellekteki bir
  yanıt, oturum kapandıktan sonra "hâlâ geçerli" görünerek yanlış bilgi verir.

## Sürümleme

Önbellek adı `mp-mobile-<MOBILE_ASSET_VERSION>` biçimindedir. Sürüm artınca:

1. Yeni service worker kurulur, yeni önbelleği doldurur ama **devralmaz**.
2. Kullanıcıya "Yeni sürüm hazır" bildirimi çıkar.
3. Onay verirse `skip-waiting` gönderilir; `activate` içinde `mp-mobile-`
   önekli eski önbellekler silinir.

Aynı origin'de başka bir uygulamanın önbelleği varsa **silinmez**: temizlik
yalnız `mp-mobile-` önekiyle sınırlıdır.

## Güvenli bağlam

`serviceWorker.register` yalnız güvenli bağlamda çağrılır:

```js
if (!window.isSecureContext) return;   // http://10.x.x.x → SW yok
```

Bu durumda Ayarlar ekranı "kapalı (HTTPS gerekir)" yazar. Uygulama bozulmaz:
sayfalar normal ağ üzerinden çalışmaya devam eder; yalnız çevrimdışı kabuk ve
kurulum istemi devre dışı kalır.

## Çıkış davranışı

Çıkış, ana uygulamanın `/logout` ucuna gider. Sunucu tarafında bağlantı
bilgileri ve son rapor temizlenir. İstemcide ek bir veri olmadığı için
temizlenecek bir şey kalmaz; yalnız `sessionStorage` içindeki dönem seçimi
(`mp-mobile-period`) kalır — bu bir veri değil, bir görünüm tercihidir.
