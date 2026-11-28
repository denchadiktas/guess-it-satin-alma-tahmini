"""Veri şeması ve tahmin öncesi doğrulama."""
import pandas as pd

NUMERIC = ['Administrative', 'Administrative_Duration', 'Informational', 'Informational_Duration', 'ProductRelated', 'ProductRelated_Duration', 'BounceRates', 'ExitRates', 'PageValues', 'SpecialDay']
CATEGORICAL = ['Month', 'OperatingSystems', 'Browser', 'Region', 'TrafficType', 'VisitorType', 'Weekend']
FEATURES = NUMERIC + CATEGORICAL
LABELS = {
 'Administrative':'Yönetim sayfası sayısı', 'Administrative_Duration':'Yönetim süresi (sn)',
 'Informational':'Bilgi sayfası sayısı', 'Informational_Duration':'Bilgi süresi (sn)',
 'ProductRelated':'Ürün sayfası sayısı', 'ProductRelated_Duration':'Ürün süresi (sn)',
 'BounceRates':'Hemen çıkma oranı (0–1)', 'ExitRates':'Çıkış oranı (0–1)',
 'PageValues':'Sayfa değeri (PageValues)', 'SpecialDay':'Özel güne yakınlık (0–1)',
 'Month':'Ay', 'OperatingSystems':'İşletim sistemi kodu', 'Browser':'Tarayıcı kodu',
 'Region':'Bölge kodu', 'TrafficType':'Trafik türü kodu', 'VisitorType':'Ziyaretçi türü', 'Weekend':'Hafta sonu'}
CATEGORIES = {'Month':['Feb','Mar','May','Oct','June','Jul','Aug','Nov','Sep','Dec'], 'OperatingSystems':[str(x) for x in range(1,9)], 'Browser':[str(x) for x in range(1,14)], 'Region':[str(x) for x in range(1,10)], 'TrafficType':[str(x) for x in range(1,21)], 'VisitorType':['Returning_Visitor','New_Visitor','Other'], 'Weekend':['False','True']}
COUNTS = ['Administrative','Informational','ProductRelated']

def prepare(df, features=FEATURES):
    missing = [c for c in features if c not in df.columns]
    if missing: raise ValueError('Eksik sütunlar: ' + ', '.join(missing))
    if df.empty: raise ValueError('Dosyada işlenecek satır yok.')
    x = df.loc[:, features].copy()
    for col in [c for c in NUMERIC if c in features]:
        x[col] = pd.to_numeric(x[col], errors='coerce')
        if x[col].isna().any() or not x[col].map(lambda v: pd.notna(v) and abs(v) != float('inf')).all(): raise ValueError(f'{col}: geçerli bir sayı girin.')
        if (x[col] < 0).any(): raise ValueError(f'{col}: negatif değer kullanılamaz.')
        if col in ['BounceRates','ExitRates','SpecialDay'] and (x[col] > 1).any(): raise ValueError(f'{col}: değer 0 ile 1 arasında olmalı.')
        if col in COUNTS and (x[col] % 1 != 0).any(): raise ValueError(f'{col}: tam sayı olmalı.')
    for col in [c for c in CATEGORICAL if c in features]:
        x[col] = x[col].astype(str).str.strip()
        if not x[col].isin(CATEGORIES[col]).all(): raise ValueError(f'{col}: geçersiz veya boş kategori.')
    return x
