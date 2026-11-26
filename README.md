# GEM AGENCY Instagram otomasyonu

Bu klasör ajans sitesinden ayrıdır. `muharremgem.com` koduna dokunulmaz. Sistem her gün bir konu seçer, metni yazar, görseli veya videoyu üretir. Canlı yayın başlangıçta kapalıdır. Bilgisayar kapalıyken paylaşım, bu depo GitHub’a gittikten sonra GitHub Actions ile olur.

## Ne üretiyor

Haftanın varsayılan düzeni, İstanbul saatiyle 10:30:

| Gün | Format |
| --- | --- |
| Pazartesi, çarşamba, cuma | Reels, 9:16, yaklaşık 26 saniye |
| Salı, perşembe, cumartesi | 6 slaytlık carousel, 1080×1080 |
| Pazar | Tek görsel, 1080×1350 |

İki Reels şablonu var. `kinetic` hareketli tipografi, `screen` tarayıcı çerçevesinde mini rehber. `assets/recordings/` içine kullanım hakkı sizde olan bir mp4 veya mov koyarsanız `screen` şablonu o kaydı kadraja alır. Kayıt yoksa marka grafiği ve hareketli metinle videoyu bitirir.

Son 30 günde kullanılan konu kimliği ve başlık tekrar seçilmez. Aynı konu, başlığı değişse bile bu süre dolmadan çıkmaz. Konu kalmazsa gönderi yayınlanmaz.

Metinlerde müşteri adı, sonuç, istatistik ve garanti üretilmez. Vaka ancak `content/topics.json` içine `source` yazılırsa eklenebilir.

## Neden bu yol

n8n Cloud ücretlidir. Kendi sunucunuzda n8n, bilgisayar kapalıyken çalışmaz. Claude API ücretlidir. Şifre isteyen hazır Instagram repoları kullanılmadı. Meta’nın kendi yayın rehberi esas alındı: [Content Publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing).

Metin, repodaki 36 konuluk Türkçe bankadan gelir. Böylece günlük iş bir API kotasına veya kartına bağlanmaz. Gemini API’nin ücretsiz katı kart istemez; ücretli kata geçiş kart ve en az 5 dolar ön ödeme ister ([billing](https://aistudio.google.com/docs/billing), 26 Kasım 2026). Kota dolunca sistemin durması istendiği için Gemini bağlanmadı.

Görseller HTML/CSS şablonundan, Chrome ekran görüntüsüyle üretilir. Video FFmpeg ile kurulur. İkisi de hesapsız ve kotasızdır.

Video, Meta’nın devam ettirilebilir yüklemesiyle `rupload.facebook.com` adresine gider. Herkese açık bir dosya barındırıcısı gerekmez. Görseller, hesabın bağlı olduğu Facebook Sayfasına yayına alınmadan yüklenir; dönen adres Instagram kapsayıcısına verilir. GitHub Pages kullanılmadı. GitHub, Pages’i ticari site barındırmak için uygun görmüyor ([Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)).

## Ücretsiz sınırlar

26 Kasım 2026’da resmî sayfalardan okundu. Kota dolunca ücretli plana geçilmez; iş deftere yazılır ve yayınlanmaz.

- **GitHub Actions, herkese açık depo:** standart koşucular ücretsiz ve sınırsızdır. [Billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)
- **GitHub Actions, özel depo:** GitHub Free ayda 12 dolar dahili işlem hakkı verir. Linux 2 çekirdek dakika başı 0,006 dolardır; bu yaklaşık 2.000 dakikadır. [Dahil kullanım](https://docs.github.com/en/billing/reference/product-usage-included), [fiyat](https://docs.github.com/en/billing/reference/actions-runner-pricing). Günlük iş birkaç dakikadır. Aşımın karttan çekilmemesi için GitHub faturalamasında bütçe durdurmayı açın. Daha büyük koşucu seçilmedi.
- **Instagram Graph API:** yayın rehberinde gönderi başına ücret yok. Hesap, kayan 24 saatte en fazla 100 API gönderisiyle sınırlıdır; carousel tek gönderi sayılır. Aynı rehberin carousel bölümü 50 der. `media_publish` referansı da 50 der. Kod bu sayıyı ezberlemez. Yayın öncesi `content_publishing_limit` okunur; kullanım toplam kotaya eşit veya büyükse durur. Okunamazsa da durur. Kapsayıcı üst sınırı 24 saatte 400’dür.
- **FFmpeg, Chrome, fontlar:** yerel araç. Livvic ve Nunito Sans, sitedeki yazı tipleridir ve OFL lisanslıdır. Lisans metinleri `assets/fonts/` içindedir.

## Marka

Site Türkçedir. Instagram biyografisi “GEM Digital Marketing Agency” diye başlar; hizmet satırları Türkçedir. Gönderi ızgarası giriş duvarının arkasında kaldığı için eski gönderilerin dili okunamadı. Varsayılan dil Türkçedir. İngilizce için `config/settings.json` içinde `language` değerini `en` yapın ve `content/topics.json` içine `lang: en` konular ekleyin. İngilizce konu yoksa sistem o gün yayınlamaz.

Renkler siteden alındı: turuncu `#ff3900`, kehribar `#ff7100`, lacivert `#2a284f`, zemin `#1a1b1e`, mavi `#2966be`. Logo: `https://muharremgem.com/assets/img/logo/logoturuncu.png`.

## Komutlar

Proje klasöründe:

```bash
python3 -m unittest tests.test_planner
python3 -m gem_ig doctor
python3 -m gem_ig demo
python3 -m gem_ig run --dry-run
python3 -m gem_ig run
```

`demo` anahtarsız örnek üretir ve takvimi harcamaz. Çıktı `output/demo/` altındadır.

`run` tek başına yayınlamaz. Canlı yayın için üç kapı birden açık olmalıdır:

1. `config/settings.json` içinde `"publish_enabled": true`
2. Ortam değişkeni `PUBLISH=true`
3. Komut `python3 -m gem_ig run --publish`

Biri eksikse konu seçilmez ve dosya üretilmez.

Takvim `config/schedule.json` içindedir. Saati değiştirirseniz `.github/workflows/instagram.yml` içindeki cron’u da değiştirin. `doctor` İstanbul saatine karşılık gelen UTC cron’u yazar. Türkiye yaz saati uygulamaz; 10:30, `30 7 * * *` eder.

## Bilgisayar kapalıyken

1. Bu klasörü GitHub’a koyun. Herkese açık depo, Actions dakikasını dahil kullanıma düşürmez.
2. Depoda Actions’ın açık olduğundan emin olun.
3. Aşağıdaki Meta adımlarını bitirin.
4. Üç yayın kapısını açın.
5. Workflow her gün 10:30 İstanbul’da uyanır. Depo özel ise bütçe durdurmayı açın.

Workflow’un `demo` seçeneği yayınlamaz ve çıktıyı artifact olarak saklar. `daily` seçeneği, kapılar açıksa gerçekten paylaşır.

## Meta yetkisi

Instagram şifresi hiçbir yere yazılmaz. Jetonlar yalnızca GitHub secret veya yerel `.env` içindedir. `.env` repoya girmez. Örnek adlar `.env.example` dosyasındadır.

Hesap profesyonel (işletme veya içerik üretici) olmalı ve bir Facebook Sayfasına bağlı olmalıdır.

1. [developers.facebook.com](https://developers.facebook.com/) üzerinde ücretsiz uygulama açın. Uygulama türü işletme olsun.
2. Ürün olarak Facebook Login ve Instagram ekleyin. Devam ettirilebilir video yüklemesi Facebook Login ister; yalnızca Instagram Login bu video yolunu açmaz.
3. İzinler: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`. Sayfa rolü Business Manager üzerinden verildiyse Meta ayrıca `ads_management` ve `ads_read` isteyebilir. Panel bunu söylerse ekleyin.
4. Uygulama geliştirme modundayken yalnızca uygulamada rolü olan hesaplar yayın yapabilir. Kendi hesabınız için uygulama incelemesi gerekmez. Başka hesaplara yayın açmayın.
5. Graph API Explorer veya giriş akışıyla kısa ömürlü kullanıcı jetonu alın. Uzun ömürlüye çevirin:

```bash
curl -G "https://graph.facebook.com/v27.0/oauth/access_token" \
  --data-urlencode "grant_type=fb_exchange_token" \
  --data-urlencode "client_id=UYGULAMA_KIMLIGI" \
  --data-urlencode "client_secret=UYGULAMA_SIRRI" \
  --data-urlencode "fb_exchange_token=KISA_OMURLU_JETON"
```

6. Sayfa jetonunu ve Instagram kimliğini alın. Sayfa jetonu, uzun ömürlü kullanıcı jetonundan üretildiyse süresi dolmaz. Kullanıcı jetonunun kendisi yaklaşık 60 günde düşer; onu secret yapmayın.

```bash
curl -G "https://graph.facebook.com/v27.0/me/accounts" \
  --data-urlencode "fields=name,id,access_token,instagram_business_account" \
  --data-urlencode "access_token=UZUN_OMURLU_KULLANICI_JETONU"
```

7. GitHub’da şu secret’ları oluşturun. Değerleri sohbete veya koda yapıştırmayın.

| Secret | Ne |
| --- | --- |
| `META_PAGE_ACCESS_TOKEN` | Sayfa erişim jetonu |
| `IG_USER_ID` | `instagram_business_account.id` |
| `FACEBOOK_PAGE_ID` | Sayfa kimliği |

8. Depo değişkeni `IG_PUBLISH` değerini `true` yapın. Bu, workflow’daki `PUBLISH` ortamıdır.
9. `config/settings.json` içinde `publish_enabled` değerini `true` yapıp bu değişikliği depoya alın.

## İlk canlı deneme

Otomatik saati beklemeden, Actions sekmesinden **Instagram** workflow’unu `daily` ile bir kez çalıştırın. Tek gönderi çıkmalıdır. Aynı gün yeniden çalışırsa defter ve hesaptaki son gönderiler kontrol edilir; ikinci kopya açılmaz. Kapsayıcı durumu `IN_PROGRESS`, `ERROR` veya okunamaz ise yeni gönderi açılmaz.

İş bittikten sonra workflow’un `Instagram yayın defterini güncelle` commit’ini görebilmeniz gerekir. Dal koruması bu commit’i geri çevirirse ertesi gün çift gönderi riski doğar. Dal, Actions’ın `data/ledger.json` ve `data/history.json` yazmasına izin vermelidir.

## Kota ve hata

Şu hallerde yayın yapılmaz ve `data/ledger.json` içine neden yazılır: secret eksik, kota dolu, kota okunamadı, taze konu kalmadı, medya hazırlanamadı, kapsayıcı durumu belirsiz. Ücretli bir API’ye geçiş yoktur.

## Bu turda doğrulananlar

Yerel demo ve birim testleri bu makinede çalıştırıldı. Meta hesabına giriş, jeton ve gerçek yayın bu turda yok. Onlar yukarıdaki yetki adımına kadar durur.
