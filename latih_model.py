"""Pelatihan model harga mobil bekas Carmudi.
Jalankan dari direktori utama dashboard:
    python latih_model.py
Menghasilkan model_terbaik.joblib dan hasil_pemodelan.joblib.
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Carmudi_Final_Dataset.xlsx"
TARGET = "price"
FITUR = ["brand", "year", "mileage_km", "transmisi", "tipe_bahan_bakar",
         "engine_cc_clean", "kapasitas_kursi", "velg_depan_inci"]
KATEGORIK = ["brand", "transmisi", "tipe_bahan_bakar"]
NUMERIK = [c for c in FITUR if c not in KATEGORIK]


def buat_pipeline(estimator):
    numerik = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])
    kategorik = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore"))
    ])
    praolah = ColumnTransformer([
        ("numerik", numerik, NUMERIK),
        ("kategorik", kategorik, KATEGORIK)
    ])
    return Pipeline([("praolah", praolah), ("model", estimator)])


def metrik(y_asli, y_prediksi):
    return {
        "MAE": float(mean_absolute_error(y_asli, y_prediksi)),
        "RMSE": float(np.sqrt(mean_squared_error(y_asli, y_prediksi))),
        "R2": float(r2_score(y_asli, y_prediksi))
    }


def main():
    # Kelompokkan berdasarkan seluruh fitur model, tanpa harga.
    data = pd.read_excel(DATA, sheet_name="Data_EDA")
    data.loc[data["tipe_bahan_bakar"].eq("Electric"), "engine_cc_clean"] = 0
    if data[TARGET].isna().any():
        raise ValueError("Target kosong")
    groups = pd.util.hash_pandas_object(data[FITUR], index=False)
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(data, groups=groups))
    train, test = data.iloc[tr].copy(), data.iloc[te].copy()
    train_groups, test_groups = groups.iloc[tr], groups.iloc[te]
    assert not set(train_groups).intersection(test_groups)
    train_asli = len(train)
    overlap = test_groups.isin(set(train_groups))
    test_bersih = test.copy()
    audit = {"baris_eda": len(data), "duplikat_seluruh_kolom": int(data.duplicated().sum()),
             "baris_berulang_fitur_dan_harga": int(data.duplicated(FITUR+[TARGET]).sum()),
             "jumlah_kelompok": int(groups.nunique()), "kelompok_training": int(train_groups.nunique()),
             "kelompok_testing": int(test_groups.nunique())}
    with pd.ExcelWriter(DATA, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        train[[TARGET]+FITUR].to_excel(writer, sheet_name="Training", index=False)
        test[[TARGET]+FITUR].to_excel(writer, sheet_name="Testing", index=False)

    model_dict = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=350, min_samples_leaf=2, random_state=42,
            n_jobs=2, max_features=0.9
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=250, learning_rate=0.04, max_depth=2,
            loss="huber", random_state=42, subsample=0.9
        )
    }
    cv = GroupKFold(n_splits=5)
    for a, b in cv.split(train, groups=train_groups):
        assert not set(train_groups.iloc[a]).intersection(train_groups.iloc[b])
    hasil_cv, pipelines = [], {}
    for nama, estimator in model_dict.items():
        pipe = buat_pipeline(estimator)
        skor = cross_validate(
            pipe, train[FITUR], train[TARGET], cv=cv, groups=train_groups,
            scoring={"mae": "neg_mean_absolute_error",
                     "rmse": "neg_root_mean_squared_error", "r2": "r2"},
            n_jobs=2, return_train_score=False
        )
        hasil_cv.append({
            "Model": nama,
            "CV MAE": float(-skor["test_mae"].mean()),
            "CV RMSE": float(-skor["test_rmse"].mean()),
            "CV R²": float(skor["test_r2"].mean()),
            "Simpangan Baku MAE": float(skor["test_mae"].std())
        })
        pipelines[nama] = pipe

    tabel_cv = pd.DataFrame(hasil_cv).sort_values("CV MAE").reset_index(drop=True)
    terbaik_nama = tabel_cv.loc[0, "Model"]
    terbaik = pipelines[terbaik_nama]
    terbaik.fit(train[FITUR], train[TARGET])

    pred_test = terbaik.predict(test[FITUR])
    evaluasi_test = metrik(test[TARGET], pred_test)
    pred_bersih = terbaik.predict(test_bersih[FITUR]) if len(test_bersih) else np.array([])
    evaluasi_bersih = metrik(test_bersih[TARGET], pred_bersih) if len(test_bersih) else {}

    # Permutation importance pada test tanpa baris identik training.
    sumber_importance = test_bersih if len(test_bersih) >= 10 else test
    skor_importance = permutation_importance(
        terbaik, sumber_importance[FITUR], sumber_importance[TARGET],
        n_repeats=8, random_state=42, scoring="neg_mean_absolute_error", n_jobs=2
    )
    importance = pd.DataFrame({
        "Fitur": FITUR,
        "Penurunan Skor": skor_importance.importances_mean,
        "Simpangan Baku": skor_importance.importances_std
    }).sort_values("Penurunan Skor", ascending=False).reset_index(drop=True)

    hasil = {
        "model_terbaik": terbaik_nama,
        "fitur": FITUR,
        "target": TARGET,
        "cv": tabel_cv,
        "evaluasi_testing": evaluasi_test,
        "evaluasi_testing_tanpa_overlap": evaluasi_bersih,
        "prediksi_testing": pd.DataFrame({
            "Harga Aktual": test[TARGET].to_numpy(),
            "Harga Prediksi": pred_test,
            "Residual": test[TARGET].to_numpy() - pred_test,
            "Overlap Training": overlap.to_numpy()
        }),
        "feature_importance": importance,
        "diagnostik": {
            **audit,
            "jumlah_training_awal": int(train_asli),
            "duplikat_training_dihapus": int(train_asli-len(train)),
            "jumlah_training_model": int(len(train)),
            "jumlah_testing": int(len(test)),
            "testing_overlap_training": int(overlap.sum()),
            "jumlah_testing_tanpa_overlap": int(len(test_bersih))
        }
    }
    joblib.dump(terbaik, ROOT / "model_terbaik.joblib")
    joblib.dump(hasil, ROOT / "hasil_pemodelan.joblib")
    tabel_cv.to_csv(ROOT / "perbandingan_model.csv", index=False)
    print("Model terbaik:", terbaik_nama)
    print("Cross-validation:\n", tabel_cv.to_string(index=False))
    print("Evaluasi seluruh Testing:", evaluasi_test)
    print("Evaluasi Testing tanpa overlap:", evaluasi_bersih)
    print("Diagnostik:", hasil["diagnostik"])
    print("File tersimpan: model_terbaik.joblib, hasil_pemodelan.joblib")

if __name__ == "__main__":
    main()
