"""Tekrarlanabilir deney: python train.py. Test verisi seçim için kullanılmaz."""
import json
from datetime import datetime
from itertools import combinations
from pathlib import Path
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve, CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, precision_score, recall_score, roc_auc_score, ConfusionMatrixDisplay)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from src.data import FEATURES, NUMERIC, CATEGORICAL, prepare

ROOT = Path(__file__).resolve().parent
SEED = 42

def pipeline(features, estimator):
    numeric = [c for c in NUMERIC if c in features]
    categorical = [c for c in CATEGORICAL if c in features]
    return Pipeline([('prep', ColumnTransformer([('num', StandardScaler(), numeric), ('cat', OneHotEncoder(handle_unknown='ignore'), categorical)])), ('model', estimator)])

def scores(y, p, threshold):
    pred = p >= threshold
    return {'roc_auc': float(roc_auc_score(y,p)), 'pr_auc': float(average_precision_score(y,p)), 'brier': float(brier_score_loss(y,p)), 'precision': float(precision_score(y,pred,zero_division=0)), 'recall': float(recall_score(y,pred,zero_division=0)), 'confusion_matrix': confusion_matrix(y,pred).tolist()}

def threshold_table(y, p):
    rows=[]
    for t in np.linspace(0,1,201):
        pred=p >= t
        fp=int(((pred==1)&(y==0)).sum()); fn=int(((pred==0)&(y==1)).sum())
        rows.append({'threshold':float(t),'fp':fp,'fn':fn,'cost':fp+5*fn})
    return pd.DataFrame(rows)

def main():
    source=ROOT/'data/raw/online_shoppers_intention.csv'
    if not source.exists(): raise SystemExit('Ham veri bulunamadı; data/KAYNAK.md dosyasındaki adresten indirin.')
    for d in ('models','results','data'): (ROOT/d).mkdir(exist_ok=True)
    raw=pd.read_csv(source); X=prepare(raw); y=raw.Revenue.astype(int)
    # Aynı özellik vektörü farklı bölümlere düşmesin. PageValues olmayan
    # temsille gruplamak her iki deney için de aynı korumayı sağlar.
    group_cols=[c for c in FEATURES if c != 'PageValues']
    groups=pd.util.hash_pandas_object(X[group_cols],index=False).to_numpy()
    splitter=StratifiedGroupKFold(n_splits=20,shuffle=True,random_state=SEED)
    folds=list(splitter.split(X,y,groups))
    # Katları yalnızca boyut ve sınıf oranı bakımından seç; model skorlarını
    # kullanma. Böylece küçük tekrarlı gruplar tabakalaşmayı bozmaz.
    def choose(available):
        target_size=len(X)*.15; target_positive=float(y.sum())*.15
        return min(combinations(available,3),key=lambda ids:
            abs(sum(len(folds[i][1]) for i in ids)-target_size)/target_size +
            abs(sum(int(y.iloc[folds[i][1]].sum()) for i in ids)-target_positive)/target_positive)
    test_folds=choose(range(20))
    val_folds=choose([i for i in range(20) if i not in test_folds])
    train_folds=[i for i in range(20) if i not in test_folds and i not in val_folds]
    test_idx=np.concatenate([folds[i][1] for i in test_folds])
    val_idx=np.concatenate([folds[i][1] for i in val_folds])
    train_idx=np.concatenate([folds[i][1] for i in train_folds])
    Xtrain,Xval,Xtest=X.iloc[train_idx],X.iloc[val_idx],X.iloc[test_idx]
    ytrain,yval,ytest=y.iloc[train_idx],y.iloc[val_idx],y.iloc[test_idx]
    train_groups=groups[train_idx]
    # Calibration CV ve GridSearchCV aynı, grupları ayıran katları kullanır.
    cv=list(StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=SEED).split(Xtrain,ytrain,train_groups))
    specs={'Lojistik regresyon': (LogisticRegression(max_iter=1500, solver='liblinear', random_state=SEED), {'model__C':[.1,1], 'model__class_weight':[None,'balanced']}),
           'Rastgele orman': (RandomForestClassifier(random_state=SEED,n_jobs=1), {'model__n_estimators':[100], 'model__max_depth':[8,None], 'model__class_weight':[None,'balanced']}),
           'Gradient boosting': (GradientBoostingClassifier(random_state=SEED), {'model__n_estimators':[80,120], 'model__max_depth':[2,3]})}
    fitted={}; validation={}; parameters={}
    for variant in ('PageValues yok','PageValues var'):
        features=[c for c in FEATURES if c != 'PageValues' or variant == 'PageValues var']
        for name,(est,grid) in specs.items():
            key=f'{name} | {variant}'
            print('Eğitiliyor:',key,flush=True)
            search=GridSearchCV(pipeline(features,est),grid,scoring='average_precision',cv=cv,n_jobs=1,refit=True)
            search.fit(Xtrain[features],ytrain)
            fitted[key]=(search.best_estimator_,features)
            p=search.predict_proba(Xval[features])[:,1]
            validation[key]=scores(yval,p,.5); parameters[key]=search.best_params_
    base_features=['ProductRelated','ProductRelated_Duration','BounceRates']
    base=pipeline(base_features,LogisticRegression(max_iter=1500,solver='liblinear',random_state=SEED))
    base.fit(Xtrain[base_features],ytrain); fitted['Üç değişkenli lojistik | temel']=(base,base_features)
    dummy=DummyClassifier(strategy='prior'); dummy.fit(Xtrain,ytrain); fitted['Çoğunluk sınıfı | temel']=(dummy,FEATURES)
    for key in list(fitted)[-2:]:
        model,features=fitted[key]; validation[key]=scores(yval,model.predict_proba(Xval[features])[:,1],.5)
    # Varsayılan kullanımda PageValues bulunmayan model tercih edilir; sonuçları etkileyen
    # değişkenin tahmin anında bilinebilirliği konusunda daha temkinli bir seçimdir.
    chosen=max([k for k in fitted if k.endswith('PageValues yok')],key=lambda k: validation[k]['pr_auc'])
    model,features=fitted[chosen]; vp=model.predict_proba(Xval[features])[:,1]
    calibrated=CalibratedClassifierCV(model, method='sigmoid', cv=cv)
    calibrated.fit(Xtrain[features], ytrain)
    cp=calibrated.predict_proba(Xval[features])[:,1]
    raw_brier=float(brier_score_loss(yval,vp)); calibrated_brier=float(brier_score_loss(yval,cp))
    calibration_used = calibrated_brier < raw_brier
    if calibration_used:
        model=calibrated; vp=cp; fitted[chosen]=(model,features)
    costs=threshold_table(yval.to_numpy(),vp); threshold=float(costs.loc[costs.cost.idxmin(),'threshold'])
    costs.to_csv(ROOT/'results/dogrulama_esik.csv',index=False)
    metrics={}; predictions=pd.DataFrame({'gercek':ytest.reset_index(drop=True)})
    for key,(m,cols) in fitted.items():
        p=m.predict_proba(Xtest[cols])[:,1]
        metrics[key]=scores(ytest,p,threshold if key==chosen else .5)
        if key==chosen:
            predictions['olasilik']=p; predictions['tahmin']=(p>=threshold).astype(int)
            detail=Xtest.reset_index(drop=True).copy(); predictions=pd.concat([detail,predictions],axis=1)
    predictions.to_csv(ROOT/'results/test_tahminleri.csv',index=False)
    predictions[predictions.gercek != predictions.tahmin].head(20).to_csv(ROOT/'results/hata_ornekleri.csv',index=False)
    joblib.dump({'model':model,'features':features,'threshold':threshold,'name':chosen},ROOT/'models/model.joblib')
    Xval.head(100).to_csv(ROOT/'data/ornek_girdi.csv',index=False)
    ConfusionMatrixDisplay(confusion_matrix(ytest,predictions.tahmin),display_labels=['Satın almadı','Satın aldı']).plot(cmap='Blues'); plt.title('Seçilen model: test kümesi'); plt.tight_layout(); plt.savefig(ROOT/'results/karisiklik_matrisi.png',dpi=130); plt.close()
    frac,mean=calibration_curve(yval,vp,n_bins=10,strategy='quantile'); plt.plot([0,1],[0,1],'--',label='İdeal'); plt.plot(mean,frac,'o-',label='Model'); plt.xlabel('Ortalama tahmin'); plt.ylabel('Gerçekleşme oranı'); plt.legend(); plt.title('Kalibrasyon — doğrulama'); plt.tight_layout(); plt.savefig(ROOT/'results/kalibrasyon.png',dpi=130); plt.close()
    importance=permutation_importance(model,Xtest[features],ytest,n_repeats=3,random_state=SEED,scoring='average_precision',n_jobs=1)
    imp=pd.Series(importance.importances_mean,index=features).sort_values(ascending=False); imp.to_csv(ROOT/'results/ozellik_onemi.csv',header=['onem'])
    imp.head(5).sort_values().plot.barh(); plt.title('En etkili beş özellik (test PR-AUC)'); plt.tight_layout(); plt.savefig(ROOT/'results/ozellik_onemi.png',dpi=130); plt.close()
    result={'egitim_tarihi':datetime.now().strftime('%Y-%m-%d'), 'satir_sayisi':len(raw), 'sinif_sayilari':y.value_counts().to_dict(), 'bolmeler':{'egitim':len(Xtrain),'dogrulama':len(Xval),'test':len(Xtest)}, 'bolme_satin_alma_oranlari':{'egitim':float(ytrain.mean()),'dogrulama':float(yval.mean()),'test':float(ytest.mean())}, 'bolme_yontemi':'PageValues hariç aynı özellik vektörleri gruplanarak 20 tabakalı grubun 14/3/3 paylaştırılması', 'ayni_grup_kesisimi':{'egitim_dogrulama':len(set(groups[train_idx]) & set(groups[val_idx])), 'egitim_test':len(set(groups[train_idx]) & set(groups[test_idx])), 'dogrulama_test':len(set(groups[val_idx]) & set(groups[test_idx]))}, 'secili_model':chosen,'esik':threshold,'maliyetler':{'yanlis_pozitif':1,'yanlis_negatif':5},'secim_olcutu':'PageValues olmadan doğrulama PR-AUC','validation':validation,'test':metrics,'parametreler':parameters, 'kalibrasyon':{'ham_brier_dogrulama':raw_brier,'kalibre_brier_dogrulama':calibrated_brier,'kalibrasyon_kullanildi':calibration_used,'yontem':'sigmoid, eğitim verisinde 3 katlı çapraz doğrulama'}}
    (ROOT/'results/metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Tamamlandı:',chosen,'eşik:',threshold,flush=True)
if __name__=='__main__': main()
