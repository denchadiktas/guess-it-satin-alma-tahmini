# Guess it! — Satın Alma Olasılığı Tahmini

UCI Online Shoppers verisiyle alışveriş oturumunun satın almayla sonuçlanma olasılığını tahmin eden eğitim amaçlı Python masaüstü uygulaması. Uygulama sonuçlarını yerel kayıtlı modelden üretir; kurulumdan sonra internet veya GPU gerektirmez.

## Kurulum

Python 3.11 veya 3.12 ve Tkinter gereklidir. Proje bu iki Python sürümünde macOS üzerinde sınanmıştır. macOS'ta Tkinter içeren python.org Python sürümü önerilir; Linux'ta gerekirse dağıtımın Tk paketi (ör. python3-tk) ayrıca kurulmalıdır. Komutları proje klasöründe çalıştırın.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

İlk sekmede oturum bilgileriyle analiz yapılır. Toplu İşlem sekmesinde `data/ornek_girdi.csv` yüklenip sonuçlar kaydedilebilir. Model açılışta yeniden eğitilmez.

## Eğitimi tekrarlama

`data/KAYNAK.md` dosyasındaki adresten ham veriyi indirip `data/raw/online_shoppers_intention.csv` yoluna yerleştirin. Sonra:

```bash
python train.py
```

Betiğin ürettiği model `models/`, ölçümler ve grafikler `results/` altındadır. Rastgelelik tohumu 42'dir. Proje raporunda yalnızca üretilmiş sonuçlar kullanılmalıdır. Model ve bağımlılık sürümleri tutarlı olmalıdır.

## Uygulama ekranları

**Tekli analiz:** Bir oturumun tahmini ve seçilen karar eşiği.

![Tekli analiz ekranı](docs/ekranlar/01_tekli_analiz.png)

**Toplu analiz:** Örnek CSV dosyasındaki oturumların sonuçları.

![Toplu analiz ekranı](docs/ekranlar/02_toplu_analiz.png)

**Model performansı:** Test sonuçları ve karışıklık matrisi.

![Model performansı ekranı](docs/ekranlar/03_model_performansi.png)

## Deneyin kısa açıklaması

Veri sınıf oranları korunarak yaklaşık %70 eğitim, %15 doğrulama, %15 test olarak ayrılır. PageValues hariç tüm özellikleri aynı olan kayıtlar aynı bölümde ve aynı çapraz doğrulama katında tutulur; katlar yalnızca boyut ve sınıf oranlarına göre belirlenir. Ön işleme yalnızca eğitim bölümünde öğrenilir. Üç algoritma ve temel yöntemler karşılaştırılır; adayların hiperparametreleri eğitim verisinde çapraz doğrulamayla seçilir. Varsayılan olarak PageValues içermeyen en iyi doğrulama PR-AUC model seçilir. Kalibrasyon, eğitimde çapraz doğrulama ile üretilir ve doğrulama Brier skoruyla değerlendirilir. Karar eşiği, örnek 1:5 hata maliyeti ile doğrulama kümesinde seçilir; kullanıcı maliyetleri değiştirebilir. Test sonuçları seçimden sonra üretilir.

## Sınırlılıklar

Veri tek bir açık veri kümesidir; başka bir site veya dönem için aynı performans beklenmemelidir. PageValues ve diğer oturum özetlerinin tahmin anındaki erişilebilirliği ayrıca incelenmelidir. Eşik yakınındaki 0,10 aralığı manuel kontrol için seçilmiş basit bir kuraldır; olasılık bantları gösterim amaçlıdır. Uygulama karar desteği sağlar, otomatik pazarlama yapmaz. Kaynak ve lisans `data/KAYNAK.md` dosyasındadır.
