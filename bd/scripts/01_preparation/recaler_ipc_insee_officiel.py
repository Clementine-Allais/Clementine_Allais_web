import os
import pandas as pd

BASE = r""
PARQUET_PATH = os.path.join(BASE, "data", "03_processed", "bd_master_standardise.parquet")
CSV_PATH = os.path.join(BASE, "data", "03_processed", "bd_master_standardise.csv")

# Moyennes annuelles officielles INSEE — IPC Ensemble des menages, France entiere, base 100 = 2015
# (2026 : estimation provisoire +0,87 % par rapport a 2025, annee en cours)
IPC_INSEE_BASE2015 = {
    2000: 79.90, 2001: 81.20, 2002: 82.80, 2003: 84.50, 2004: 86.30,
    2005: 87.90, 2006: 89.33, 2007: 90.66, 2008: 93.21, 2009: 93.29,
    2010: 94.71, 2011: 96.71, 2012: 98.60, 2013: 99.46, 2014: 99.96,
    2015: 100.00, 2016: 100.18, 2017: 101.22, 2018: 103.09, 2019: 104.23,
    2020: 104.73, 2021: 106.45, 2022: 112.01, 2023: 117.47, 2024: 119.82,
    2025: 120.95, 2026: 122.00,
}

df = pd.read_parquet(PARQUET_PATH)
old_med = df.loc[(df["est_oeuvre_originale"] == True) & (df["prix_reel_2025"] > 0), "prix_reel_2025"].median()

df["ipc_france_base2015"] = df["vente_annee"].map(IPC_INSEE_BASE2015).astype(float)
assert df["ipc_france_base2015"].notna().all(), "Annees manquantes dans IPC_INSEE_BASE2015"

IPC_2025 = IPC_INSEE_BASE2015[2025]
df["prix_reel_2025"] = (df["prix_hors_frais"] * (IPC_2025 / df["ipc_france_base2015"])).round(2)
df["estimation_reelle_2025"] = (df["estimation_moyenne"] * (IPC_2025 / df["ipc_france_base2015"])).round(2)

new_med = df.loc[(df["est_oeuvre_originale"] == True) & (df["prix_reel_2025"] > 0), "prix_reel_2025"].median()
print(f"IPC INSEE officiel applique (2015=100.00, 2025=120.95).")
print(f"Mediane originaux vendus : avant = {old_med:.2f} EUR | apres = {new_med:.2f} EUR (diff = {(new_med/old_med-1)*100:+.3f}%)")

df.to_parquet(PARQUET_PATH, index=False)
df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
print("Parquet et CSV sauvegardes.")
