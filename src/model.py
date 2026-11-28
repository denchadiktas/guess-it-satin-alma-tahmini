"""Arayüzden bağımsız tahmin; model uygulama açılışında eğitilmez."""
from pathlib import Path
import joblib
import pandas as pd
from src.data import prepare

ROOT = Path(__file__).resolve().parent.parent

def predict(df: pd.DataFrame, threshold=None) -> pd.DataFrame:
    bundle = joblib.load(ROOT / 'models' / 'model.joblib')
    x = prepare(df, bundle['features'])
    probability = bundle['model'].predict_proba(x)[:, 1]
    threshold = bundle['threshold'] if threshold is None else float(threshold)
    result = df.copy()
    result['satin_alma_olasiligi'] = probability
    result['karar'] = ['Satın alma bekleniyor' if p >= threshold else 'Satın alma beklenmiyor' for p in probability]
    result['olasilik_bandi'] = ['Düşük' if p < .3 else 'Orta' if p < .7 else 'Yüksek' for p in probability]
    result['manuel_kontrol'] = ['Önerilir' if abs(p - threshold) < .1 else '' for p in probability]
    return result
