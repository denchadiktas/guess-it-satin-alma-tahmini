# İlk veri incelemesi ve çalışma planı

İncelenen veri: UCI Online Shoppers Purchasing Intention. Kaynak ve lisans için `data/KAYNAK.md` dosyasına bakın. İlk inceleme 28 Kasım 2026 tarihinde indirilen ham dosya üzerinden yapılmıştır.

## İlk bulgular

- 12.330 satır ve hedef dahil 18 sütun vardır; her satır bir oturumu temsil eder.
- `Revenue` hedef değişkendir: 1.908 (%15,47) satın alma, 10.422 (%84,53) satın alma olmayan oturum.
- Boş hücre yoktur. 125 satır, bütün sütunları bakımından daha önceki bir satırla aynıdır. Bu kayıtların gerçekten aynı oturum olup olmadığı bilinmediğinden otomatik olarak silinmemiştir; bölme ve değerlendirme üzerindeki olası etkisi incelenmelidir.
- 17 girdi sütunu vardır. Oturumu tarif ederler; yaş, maaş veya isim içermezler.

## Girdi sözlüğü

| Alan | Anlamı | Arayüz yaklaşımı |
|---|---|---|
| Administrative, Informational, ProductRelated | İlgili türde ziyaret edilen sayfa sayısı | Negatif olmayan tam sayı |
| Administrative_Duration, Informational_Duration, ProductRelated_Duration | Bu tür sayfalarda geçirilen süre | Negatif olmayan sayı; saniye |
| BounceRates, ExitRates | Oturuma ait çıkma ve çıkış oranları | 0–1 arasında sayı |
| PageValues | Ziyaret edilen sayfalarla ilgili değer ölçüsü | Ayrı model ve açık uyarıyla kullanılır |
| SpecialDay | Özel güne yakınlık ölçüsü | 0–1 arasında sayı |
| Month | Ziyaret ayı | Veri setindeki 10 seçenek |
| OperatingSystems, Browser, Region, TrafficType | Veri setindeki sayısal kategori kodları | Kod seçimi; anlamları bilinmeyen kodlara isim uydurulmaz |
| VisitorType | Yeni, geri dönen veya diğer ziyaretçi | Seçim listesi |
| Weekend | Hafta sonu durumu | Evet/hayır |

## Deney taslağı

1. Sınıf oranını koruyarak %70 eğitim, %15 doğrulama ve %15 test bölmesi yap. Rastgele tohumları sabitle.
2. Çoğunluk sınıfı ve üç değişkenli lojistik regresyonu temel yöntemler olarak ölç.
3. Tüm uygun girdilerle lojistik regresyon, rastgele orman ve gradient boosting modellerini eğitim kümesi içinde çapraz doğrulamayla seç. Ön işleme adımlarını eğitim verisine bağlı pipeline içinde tut.
4. `PageValues` ile ve onsuz deneyleri karşılaştır. Tahmin anında değişkenlerin kullanılabilirliğini araştır; `PageValues` için özellikle sonuçla ilişkili bilgi sızıntısı olasılığını tartış. Oturum sonu özetleri, oturum sürerken yapılacak tahminlerde aynı haliyle bilinemeyebilir.
5. Kalibrasyon eğrisi ve Brier puanını değerlendir; gerekiyorsa eğitim verisinde çapraz doğrulama ile kalibre et. Yanlış pozitif ve yanlış negatif maliyetlerinden hareketle eşiği doğrulama kümesinde seç.
6. Test kümesini seçimler tamamlandıktan sonra değerlendir. ROC-AUC, PR-AUC, precision, recall, karışıklık matrisi ve permütasyon önemlerini kaydet. En az 10 hatayı ayrı ayrı incele.

## Uygulama planı

Python ve Tkinter/ttk ile altı sekme: Tekli Analiz, Toplu İşlem, Model Karşılaştırma, Karar ve Maliyet Analizi, Veri ve Özellik Analizi, Hakkında. Uygulama kayıtlı modeli yüklemeli, çevrimdışı çalışmalı ve `src/model.py` içindeki DataFrame alıp döndüren `predict(df)` işlevini kullanmalı.

Eşik veya maliyet etkileşimlerinin açıklamasında kullanılan verinin doğrulama kümesi olduğu belirtilmeli; test kümesi ayar aracı olarak kullanılmamalıdır. Eğitim ve raporlama tamamlanmadan herhangi bir performans sonucu iddia edilmemelidir.

## Akademik çalışma

Proje bireyseldir. Yapay zekâ desteği raporda beyan edilmeli; kod ve yöntem öğrenci tarafından anlaşılmalı, veri yorumları, hata analizi ve sınırlılıklar öğrencinin kendi değerlendirmesi olmalıdır.
