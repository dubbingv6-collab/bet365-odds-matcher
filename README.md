# Bet365 Geçmiş Oran Eşleştirme

Android telefonda Chrome üzerinden kullanılabilen, Python + Streamlit tabanlı futbol oran analiz uygulaması.

## Neler var?

- Tarihsel maç verisi **yalnızca Football-data.co.uk** CSV dosyalarından alınır.
- Oran şirketi **yalnızca Bet365**: uygulama `B365` ile başlayan oran kolonlarını otomatik bulur. Bet365 olmayan kolonlar eşleştirme listesine girmez.
- Sezonlar: 2024/25, 2025/26, 2026/27.
- İngiltere, İskoçya, Almanya, İtalya, İspanya, Fransa, Hollanda, Belçika, Portekiz, Türkiye ve Yunanistan lig dosyaları kontrol edilir. Kaynakta bulunmayan lig/sezon dosyası hata raporuna yazılır.
- Kullanıcı gelecek maçın güncel oranlarını elle girer. Otomatik oran çekme yoktur.
- İstenen oran kolonlarının tamamı geçmiş maçta mevcut değilse o maç eşleştirme havuzuna girmez. Eksik veri doldurulmaz.
- Bütün oranlar eşit ağırlıklıdır. Mesafe:

  `D = sqrt(mean(log(historical_odds / target_odds) ** 2))`

- En yakın 20/50/100/200/500 maç seçilebilir; lig, sezon, tarih ve takım rolü filtreleri vardır.
- Analiz: MS1/X/2, çifte şans, toplam gol çizgileri, KG, takım golü, ilk yarı ve devre/maç sonuçları; kaynak verisi varsa şut, isabetli şut, korner, faul, kart, ofsayt ve diğer maç istatistikleri.
- Asya handikap oranları seçildiğinde handicap çizgisi de istenir ve aynı çizgiye sahip maçlar eşleştirilir. Settlement hesaplaması kaynakta çizgi ve skor varsa yapılır.
- Her sonuç satırında kendi geçerli örneklem sayısı bulunur.
- Walk-forward backtest, test maçından önceki tarihlerdeki maçlarla çalışır.
- Güncelleme raporu yeni/değişen/değişmeyen/atlanan kayıtları ve hata alan dosyaları gösterir.
- SQLite yerel veri tabanı kullanılır; ham CSV kolonları kaybolmadan saklanır.

## GitHub'a yüklemeden önce

1. GitHub'da yeni bir repository oluştur.
2. Bu klasördeki dosyaları repository'nin köküne yükle (ZIP dosyasını değil, ZIP içeriğini).
3. GitHub repository ayarlarında Actions'ın çalışmasına izin ver.
4. İlk veri tabanını oluşturmak için **Actions → Refresh Football-Data database → Run workflow** yoluyla workflow'u elle çalıştır. Workflow dosyası her gün 05:17 UTC'de de çalışır; veritabanı değişirse SQLite dosyasını repoya commit eder.
5. Streamlit Community Cloud'da **New app** seç, GitHub repository'ni bağla, `app.py` dosyasını ana dosya olarak seç ve deploy et.
6. GitHub Actions veritabanı commit ettiğinde Streamlit uygulaması repository güncellemesiyle yeniden deploy olur. İlk kurulumda Actions workflow'unu tamamlatıp sonra Streamlit'i deploy etmek daha sağlıklıdır.

## Android'de kullanım

Streamlit Cloud'un verdiği uygulama adresini Chrome'da aç. Chrome menüsünden **Ana ekrana ekle** diyerek uygulama kısayolu oluşturabilirsin.

## Yerel bilgisayarda çalıştırma

Python 3.11 veya 3.12 önerilir.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Kalıcı veri ve ücretsiz servis notu

Streamlit Community Cloud yerel diski kalıcı depolama garantisi vermez. Bu nedenle günlük GitHub Actions workflow'u SQLite dosyasını repoya kaydeder. Uygulama içindeki **GÜNCELLE** düğmesi o anki çalışan örneğin veritabanını günceller; bulut servisi yeniden başlatılırsa bu yerel değişiklik kaybolabilir. Kalıcı bulut verisi için GitHub Actions workflow'unu çalıştırıp veritabanı commit'inin tamamlanmasını bekle.

GitHub repository'sine SQLite veritabanı eklenir. Veri tabanı büyürse GitHub'ın dosya boyutu sınırlarına yaklaşabilir; bu durumda kalıcı disk/harici veritabanı hizmetine geçmek gerekir. Ücretsiz ve sınırsız depolama garantisi yoktur.

## Oran zamanlaması hakkında

- `B365H`, `B365D`, `B365A`: Football-data'daki Bet365 erken alınmış oran kolonlarıdır; gerçek ilk açılış oranı oldukları varsayılmaz.
- `B365CH`, `B365CD`, `B365CA`: Bet365 kapanış oranlarıdır.
- Kullanıcının maçtan saatler önce elle girdiği güncel oranlar, tarihsel erken veya kapanış oranlarıyla aynı zaman damgasını temsil etmeyebilir. Bu nedenle benzerlik yaklaşık tarihsel fiyat karşılaştırmasıdır.

## Bilinen veri sınırları

- Her market her lig/sezonda bulunmaz; kaynakta olmayan market boş kalır.
- Kaynak CSV'sinde olmayan sonuç veya istatistik türetilmez.
- Doğru skor frekansı gösterilir; ancak oranı kaynakta bulunmayan doğru skor marketi için bahis getirisi/ROI hesaplanmaz.
- Asya handikap hesapları yalnızca ilgili çizgi ve skor alanları mevcutsa yapılır. Çeyrek çizgiler yarım bahis mantığıyla hesaplanır.
- Bu araç tahmin garantisi veya bahis tavsiyesi vermez. Örneklem büyüklüğü, veri kalitesi ve zamanlama farkı dikkate alınmalıdır.

## Test

```bash
pytest -q
```
