# Deney düzeni kontrolü

## Bölme ve tekrarlar

PageValues hariç tüm girdileri aynı olan kayıtlar aynı grupta tutulur. Tabakalı grup katlarından boyut ve hedef oranı bakımından uygun katlar seçilir; seçimde model sonuçları kullanılmaz. Eğitimde çapraz doğrulama ve kalibrasyon da bu grupları ayırır. Eğitim/doğrulama/test grup kesişimleri `results/metrics.json` içinde kayıtlıdır. Bu kontrol aynı özellik vektörlerini ayırır; kimlik bilgisi olmadığı için farklı özelliklere sahip aynı ziyaretçiyi veya diğer ilişkili kayıtları tespit edemez.

Dönüştürücüler her eğitim katında pipeline içinde öğrenilir. PageValues ile ve onsuz aynı bölmeler üzerinde modeller karşılaştırılır; uygulama modeli PageValues olmayan adaylar arasından doğrulama PR-AUC ile seçilir. Kalibrasyonun uygulanıp uygulanmayacağı doğrulama Brier puanına göre seçilir. Eşik doğrulama verisinde, test skorları hesaplanmadan seçilir. CSV örneği doğrulama verisinden alınır; test tahminleri ayrıca results altındadır.

## Son kontrol

Aynı ortamda eğitim ardışık iki kez çalıştırıldığında `metrics.json`, `test_tahminleri.csv` ve `dogrulama_esik.csv` dosyalarının SHA-256 değerleri aynı çıktı. Bu, farklı işletim sistemlerinde veya kütüphane sürümlerinde bit düzeyinde aynı sonucu garanti etmez.

Önceki NumPy 2.1.3 sürümünde macOS üzerinde matris çarpımı RuntimeWarning uyarıları gözlendi. NumPy 1.26.4 ve SciPy 1.16.3 ile Python 3.11 ve Python 3.12 ortamlarında eğitim uyarısız çalıştı; model seçimi, eşik ve raporlanan ölçümler uyuştu. Bu testler aynı macOS bilgisayarda yapıldığından diğer işletim sistemlerinde aynı sonucu garanti etmez.
