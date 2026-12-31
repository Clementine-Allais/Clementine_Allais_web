"""
=============================================================================
OUTIL LOCAL D'ANNOTATION HUMAINE EN AVEUGLE (GOLD STANDARD — 50 PLANCHES)
=============================================================================
Lance une interface web locale legere dans votre navigateur :
    python outil_annotation_humaine_50_planches.py

Ameliorations v2 :
  - Nettoyage automatique des URLs multiples separees par '|' (15/50 lots).
  - Pre-telechargement en parallele dans le cache local '.cache_images_50/'
    (affichage 100% instantane, 0 latence reseau, 0 erreur CORS/proxy).
  - Serveur multithread (ThreadingHTTPServer) + selection auto de port libre.
  - Ajout de 'h_glamour' et 'h_rich_decor' pour certifier tous les resultats
    du Rapport 09 (dont Decor riche et synergie Glamour x Couleur).

Options :
    python outil_annotation_humaine_50_planches.py --prefetch
        Telecharge/verifie uniquement les 50 images en local sans ouvrir le navigateur.
    python outil_annotation_humaine_50_planches.py --score
        Affiche uniquement le bilan d'accord Humain vs IA (Kappa, F1,
        Spearman, MAE et p-values exactes) a partir du CSV sauvegarde.
    python outil_annotation_humaine_50_planches.py --reset
        Reinitialise l'echantillon vierge de 50 planches.
=============================================================================
"""
import os
import sys
import json
import socket
import urllib.parse
import webbrowser
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import numpy as np
import pandas as pd
import requests

SCRIPT_DIR     = os.path.dirname(os.path.abspath(__file__))
ROOT           = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
DATA_DIR       = os.path.join(ROOT, "data", "03_processed")
VISION_PARQUET = os.path.join(DATA_DIR, "planches_vision_features.parquet")
GOLD_CSV       = os.path.join(DATA_DIR, "validation_humaine_gold_standard.csv")
CACHE_DIR      = os.path.join(ROOT, ".cache_images_50")
DEFAULT_PORT   = 8765
N_GOLD         = 50

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}

GOLD_COLS = [
    "h_num_panels", "h_is_tableau", "h_has_bubbles",
    "h_is_color", "h_female_prominent", "h_glamour",
    "h_rich_decor", "h_is_sketch", "h_realisme",
]


def clean_url(raw_url):
    """Extrait la premiere URL valide (gere les URLs multiples separees par '|')."""
    if pd.isna(raw_url):
        return ""
    parts = [p.strip() for p in str(raw_url).split("|") if p.strip().startswith("http")]
    return parts[0] if parts else str(raw_url).strip()


def detect_mime(data):
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    return "image/jpeg"


def cache_path(idx):
    return os.path.join(CACHE_DIR, f"plate_{idx:02d}.bin")


def fetch_one_image(idx, raw_url):
    """Telecharge une image dans le cache local (avec repli sur la 2e URL si '|')."""
    p = cache_path(idx)
    if os.path.exists(p) and os.path.getsize(p) > 500:
        return idx, True, os.path.getsize(p)
    candidates = [u.strip() for u in str(raw_url).split("|") if u.strip().startswith("http")]
    last_err = "URL vide"
    for u in candidates:
        try:
            r = requests.get(u, headers=HEADERS, timeout=15)
            r.raise_for_status()
            if len(r.content) > 500:
                with open(p, "wb") as f:
                    f.write(r.content)
                return idx, True, len(r.content)
            last_err = f"Taille trop faible ({len(r.content)} octets)"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
    return idx, False, last_err


def prefetch_all_images(df_g):
    """Telecharge les 50 images en parallele dans .cache_images_50/."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    todo = []
    already = 0
    for idx, r in df_g.iterrows():
        p = cache_path(idx)
        if os.path.exists(p) and os.path.getsize(p) > 500:
            already += 1
        else:
            todo.append((idx, r["url_image"]))

    if not todo:
        print(f"Cache local pret : {already} / {len(df_g)} images deja en local ({CACHE_DIR}).", flush=True)
        return already, []

    print(f"Telechargement en local de {len(todo)} images (deja en cache : {already})...", flush=True)
    ok_n = already
    fails = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_one_image, idx, url) for idx, url in todo]
        for fut in as_completed(futs):
            idx, ok, info = fut.result()
            if ok:
                ok_n += 1
            else:
                fails.append((idx, info))
    print(f"Cache local pret : {ok_n} / {len(df_g)} images telechargees ({len(fails)} echecs).", flush=True)
    return ok_n, fails


def ensure_gold_csv(force_reset=False):
    """Cree ou charge l'echantillon aveugle stratifie de 50 planches."""
    if os.path.exists(GOLD_CSV) and not force_reset:
        df_g = pd.read_csv(GOLD_CSV, dtype={"lot_uid": str})
        # Nettoyer les URLs multiples '|' si presentes
        df_g["url_image"] = df_g["url_image"].apply(clean_url)
        # Compatibilite ascendante : ajouter les nouvelles colonnes si absentes
        changed = False
        for c in GOLD_COLS:
            if c not in df_g.columns:
                df_g[c] = np.nan
                changed = True
        if changed:
            df_g.to_csv(GOLD_CSV, index=False, encoding="utf-8")
        return df_g

    if not os.path.exists(VISION_PARQUET):
        raise FileNotFoundError(f"Fichier introuvable : {VISION_PARQUET}")

    dv = pd.read_parquet(VISION_PARQUET)
    dv["lot_uid"] = dv["lot_uid"].astype(str)
    if "status" in dv.columns:
        dv = dv[dv["status"] == "ok"].copy()
    dv["url_clean"] = dv["url_image"].apply(clean_url)
    dv = dv[dv["url_clean"].str.startswith("http")].copy()

    # Echantillonnage stratifie (50 planches) couvrant tous les effets majeurs du Rapport 09 :
    # - 10 planches Glamour / Pin-up (dont couleur + N&B)
    # - 10 planches Femme 1er plan (hors glamour)
    # - 10 planches a faible nb de cases (1-2 cases)
    # - 20 planches aleatoires sur le reste du corpus
    s_glam = dv[dv["is_glamour_or_pinup"] == True]
    pick_glam = s_glam.sample(n=min(10, len(s_glam)), random_state=42)
    used = set(pick_glam["lot_uid"])

    s_fem = dv[(dv["female_is_prominent"] == True) & (~dv["lot_uid"].isin(used))]
    pick_fem = s_fem.sample(n=min(10, len(s_fem)), random_state=42)
    used |= set(pick_fem["lot_uid"])

    s_low = dv[(pd.to_numeric(dv["num_panels"], errors="coerce") <= 2) & (~dv["lot_uid"].isin(used))]
    pick_low = s_low.sample(n=min(10, len(s_low)), random_state=42)
    used |= set(pick_low["lot_uid"])

    rest_pool = dv[~dv["lot_uid"].isin(used)]
    pick_rest = rest_pool.sample(n=min(N_GOLD - len(used), len(rest_pool)), random_state=42)

    sample_gold = pd.concat([pick_glam, pick_fem, pick_low, pick_rest]).sample(frac=1, random_state=42).reset_index(drop=True)
    df_g = pd.DataFrame({
        "lot_uid": sample_gold["lot_uid"],
        "url_image": sample_gold["url_clean"],
        "human_done": False,
    })
    for c in GOLD_COLS:
        df_g[c] = np.nan
    df_g.to_csv(GOLD_CSV, index=False, encoding="utf-8")
    # Vider l'ancien cache si reset
    if force_reset and os.path.exists(CACHE_DIR):
        for fn in os.listdir(CACHE_DIR):
            try:
                os.remove(os.path.join(CACHE_DIR, fn))
            except OSError:
                pass
    print(f"Echantillon aveugle stratifie cree ({len(df_g)} planches) -> {GOLD_CSV}")
    return df_g


def compute_metrics():
    """Calcule les metriques academiques Humain vs IA + p-values exactes."""
    from sklearn.metrics import cohen_kappa_score, f1_score, accuracy_score
    from scipy.stats import spearmanr, fisher_exact

    df_h = pd.read_csv(GOLD_CSV, dtype={"lot_uid": str})
    df_h = df_h[df_h["h_num_panels"].notna()].copy()
    if len(df_h) < 3:
        return {"n_annotated": int(len(df_h)), "binary": [], "numeric": []}

    df_ai = pd.read_parquet(VISION_PARQUET)
    df_ai["lot_uid"] = df_ai["lot_uid"].astype(str)
    ev = df_h.merge(df_ai, on="lot_uid", how="inner")

    pairs_bin = [
        ("h_is_tableau", "is_planche_tableau", "Planche tableau vs IA brut (artefact 3B)"),
        ("h_has_bubbles", "has_speech_bubbles", "Bulles de texte"),
        ("h_is_color", "is_color", "Œuvre en couleur directe"),
        ("h_female_prominent", "female_is_prominent", "Personnage féminin 1er plan"),
        ("h_glamour", "is_glamour_or_pinup", "Registre glamour / pin-up"),
        ("h_rich_decor", "has_rich_decor", "Décor riche / détaillé"),
        ("h_is_sketch", "is_sketch_or_unfinished", "Crayonné / esquisse"),
    ]
    bin_rows = []
    for col_h, col_ai, label in pairs_bin:
        if col_h not in ev.columns or col_ai not in ev.columns:
            continue
        sub = ev[[col_h, col_ai]].dropna()
        if len(sub) < 3:
            continue
        yh = sub[col_h].astype(int)
        ya = sub[col_ai].map({True: 1, False: 0, 1: 1, 0: 0}).astype(int)
        acc = round(accuracy_score(yh, ya) * 100, 1)
        kap = round(float(cohen_kappa_score(yh, ya)), 3) if (yh.nunique() > 1 and ya.nunique() > 1) else None
        f1  = round(float(f1_score(yh, ya, zero_division=0)), 3)
        ct = pd.crosstab(yh, ya).reindex(index=[0, 1], columns=[0, 1], fill_value=0).values
        _, p_fis = fisher_exact(ct)
        bin_rows.append({
            "label": label, "n": int(len(sub)),
            "accord_pct": acc, "kappa": kap, "f1": f1,
            "p_value": float(p_fis),
            "h_pos": int(yh.sum()), "ai_pos": int(ya.sum()),
        })

    # Comparer h_is_tableau avec le proxy propre (num_panels == 1)
    if "h_is_tableau" in ev.columns:
        sub_t1 = ev[["h_is_tableau", "num_panels"]].dropna()
        if len(sub_t1) >= 3:
            yh = sub_t1["h_is_tableau"].astype(int)
            ya = (pd.to_numeric(sub_t1["num_panels"], errors="coerce") == 1).astype(int)
            acc = round(accuracy_score(yh, ya) * 100, 1)
            kap = round(float(cohen_kappa_score(yh, ya)), 3) if (yh.nunique() > 1 and ya.nunique() > 1) else None
            f1  = round(float(f1_score(yh, ya, zero_division=0)), 3)
            ct = pd.crosstab(yh, ya).reindex(index=[0, 1], columns=[0, 1], fill_value=0).values
            _, p_fis = fisher_exact(ct)
            bin_rows.insert(1, {
                "label": "Planche tableau vs proxy propre (num_panels == 1)", "n": int(len(sub_t1)),
                "accord_pct": acc, "kappa": kap, "f1": f1,
                "p_value": float(p_fis),
                "h_pos": int(yh.sum()), "ai_pos": int(ya.sum()),
            })

    num_rows = []
    for col_h, col_ai, label in [
        ("h_num_panels", "num_panels", "Nombre de cases (num_panels)"),
        ("h_realisme", "style_realisme_score", "Score de réalisme (1–5)"),
    ]:
        if col_h not in ev.columns:
            continue
        sub = ev[[col_h, col_ai]].dropna()
        if len(sub) >= 3:
            xh = sub[col_h].astype(float)
            xa = pd.to_numeric(sub[col_ai], errors="coerce").astype(float)
            m = xa.notna()
            r_s, p_s = spearmanr(xh[m], xa[m])
            mae = float(np.mean(np.abs(xh[m] - xa[m])))
            num_rows.append({
                "label": label, "n": int(m.sum()),
                "spearman": round(float(r_s), 3) if pd.notna(r_s) else None,
                "p_value": float(p_s) if pd.notna(p_s) else None,
                "mae": round(mae, 2),
            })

    return {"n_annotated": int(len(ev)), "binary": bin_rows, "numeric": num_rows}


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Audit Humain en Aveugle — 50 Planches BD</title>
<style>
  :root {
    --bg: #f6f5f2; --card: #ffffff; --ink: #1e272e; --muted: #636e72;
    --primary: #1F4E79; --accent: #27AE60; --warn: #E67E22; --danger: #C0392B; --border: #dcdde1;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; font-family: Georgia, "Garamond", serif; background: var(--bg); color: var(--ink); }
  header {
    background: var(--primary); color: #fff; padding: 12px 24px; height: 58px;
    display: flex; align-items: center; justify-content: space-between; box-shadow: 0 2px 6px rgba(0,0,0,0.12);
  }
  header h1 { margin: 0; font-size: 19px; font-weight: 600; letter-spacing: 0.3px; }
  .prog-wrap { display: flex; align-items: center; gap: 14px; font-family: system-ui, sans-serif; font-size: 13px; }
  .prog-bar { width: 190px; height: 10px; background: rgba(255,255,255,0.25); border-radius: 6px; overflow: hidden; }
  .prog-fill { height: 100%; background: #2ecc71; width: 0%; transition: width 0.25s; }
  main {
    display: grid; grid-template-columns: 1.15fr 1fr; gap: 18px;
    padding: 16px 22px; max-width: 1500px; margin: 0 auto; height: calc(100vh - 58px);
  }
  .panel {
    background: var(--card); border: 1px solid var(--border); border-radius: 10px;
    padding: 14px; display: flex; flex-direction: column; min-height: 0; overflow: hidden;
  }
  .img-box {
    flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center;
    background: #14171a; border-radius: 8px; overflow: hidden; position: relative; cursor: zoom-in;
  }
  .img-box img { width: 100%; height: 100%; object-fit: contain; display: block; }
  .img-box.zoomed { cursor: zoom-out; overflow: auto; align-items: flex-start; justify-content: flex-start; }
  .img-box.zoomed img { width: 175%; height: auto; object-fit: unset; }
  .img-status {
    position: absolute; inset: 0; display: none; align-items: center; justify-content: center;
    color: #fff; font-family: system-ui, sans-serif; font-size: 14px; background: rgba(20,23,26,0.82);
    padding: 20px; text-align: center;
  }
  .img-meta {
    margin-top: 8px; font-family: system-ui, sans-serif; font-size: 12px; color: var(--muted);
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
  }
  .img-meta a { color: var(--primary); text-decoration: none; font-weight: 600; }
  .form-panel { overflow-y: auto; font-family: system-ui, -apple-system, sans-serif; }
  .field { margin-bottom: 10px; padding-bottom: 8px; border-bottom: 1px solid #f0f0f0; }
  .field label { display: block; font-weight: 600; font-size: 13.2px; margin-bottom: 5px; color: #2c3e50; }
  .field small { color: var(--muted); font-weight: 400; font-size: 11.8px; }
  .btn-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .pill {
    border: 1.5px solid #cbd5e1; background: #f8fafc; color: #1e293b; border-radius: 7px;
    padding: 5px 12px; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.1s;
  }
  .pill:hover { border-color: var(--primary); }
  .pill.active-yes { background: var(--primary); color: #fff; border-color: var(--primary); }
  .pill.active-no  { background: #475569; color: #fff; border-color: #475569; }
  .pill.active-num { background: var(--primary); color: #fff; border-color: var(--primary); }
  input[type=number] { width: 64px; padding: 5px 8px; border: 1.5px solid #cbd5e1; border-radius: 7px; font-size: 13.5px; font-weight: 600; text-align: center; }
  .actions { display: flex; gap: 10px; margin-top: 8px; padding-top: 8px; border-top: 2px solid #eef2f6; }
  .btn { border: none; border-radius: 8px; padding: 10px 15px; font-size: 13.5px; font-weight: 600; cursor: pointer; }
  .btn-save { background: var(--accent); color: #fff; flex: 1; }
  .btn-save:hover { background: #219150; }
  .btn-skip { background: #f39c12; color: #fff; }
  .btn-nav  { background: #e2e8f0; color: #1e293b; }
  .btn-score { background: rgba(255,255,255,0.18); color: #fff; border: 1px solid rgba(255,255,255,0.45); padding: 6px 12px; font-size: 12.5px; }
  .kbd { font-size: 11px; color: var(--muted); margin-top: 6px; }
  .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,0.55); display: none; align-items: center; justify-content: center; z-index: 99; }
  .modal { background: #fff; border-radius: 12px; padding: 24px; max-width: 860px; width: 92%; max-height: 85vh; overflow-y: auto; font-family: system-ui, sans-serif; }
  table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 13px; }
  th, td { border-bottom: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }
  th { background: #f1f5f9; font-weight: 700; }
  .badge-ok { background: #dcfce7; color: #166534; padding: 2px 7px; border-radius: 5px; font-weight: 600; }
</style>
</head>
<body>
<header>
  <h1>Audit Humain en Aveugle — Gold Standard (50 Planches BD)</h1>
  <div class="prog-wrap">
    <span id="progText">Chargement...</span>
    <div class="prog-bar"><div class="prog-fill" id="progFill"></div></div>
    <button class="btn btn-score" onclick="openScore()">Bilan Humain vs IA</button>
  </div>
</header>

<main>
  <section class="panel">
    <div class="img-box" id="imgBox" onclick="this.classList.toggle('zoomed')" title="Cliquer pour zoomer / dézoomer">
      <img id="plateImg" src="" alt="Planche BD">
      <div class="img-status" id="imgStatus">Chargement de l'image...</div>
    </div>
    <div class="img-meta">
      <span id="lotInfo">Planche —</span>
      <span>Cliquer pour zoomer &nbsp;·&nbsp; <a id="origLink" href="#" target="_blank" rel="noopener">Ouvrir l'original ↗</a></span>
    </div>
  </section>

  <section class="panel form-panel">
    <div class="field">
      <label>1. Nombre total de cases visibles <small>(cliquer ou saisir)</small></label>
      <div class="btn-group" id="panelBtns">
        <button class="pill" data-v="1">1</button>
        <button class="pill" data-v="2">2</button>
        <button class="pill" data-v="3">3</button>
        <button class="pill" data-v="4">4</button>
        <button class="pill" data-v="5">5</button>
        <button class="pill" data-v="6">6</button>
        <button class="pill" data-v="7">7</button>
        <button class="pill" data-v="8">8</button>
        <button class="pill" data-v="9">9</button>
        <button class="pill" data-v="10">10</button>
        <input type="number" id="numPanels" min="1" max="35" value="6" onchange="syncPanelBtns()">
      </div>
    </div>

    <div class="field">
      <label>2. Planche tableau ? <small>(1 seule case / pleine page sans découpage)</small></label>
      <div class="btn-group" data-bin="h_is_tableau">
        <button class="pill" data-b="1">Oui</button>
        <button class="pill" data-b="0">Non</button>
      </div>
    </div>

    <div class="field">
      <label>3. Bulles de texte visibles ? <small>(phylactères ou cartouches narratifs)</small></label>
      <div class="btn-group" data-bin="h_has_bubbles">
        <button class="pill" data-b="1">Oui</button>
        <button class="pill" data-b="0">Non (Muette)</button>
      </div>
    </div>

    <div class="field">
      <label>4. Œuvre en couleur directe ? <small>(aquarelle, gouache, couleur — vs N&amp;B)</small></label>
      <div class="btn-group" data-bin="h_is_color">
        <button class="pill" data-b="1">Oui (Couleur)</button>
        <button class="pill" data-b="0">Non (N&amp;B)</button>
      </div>
    </div>

    <div class="field">
      <label>5. Personnage féminin au 1er plan ? <small>(héroïne / femme clairement mise en avant)</small></label>
      <div class="btn-group" data-bin="h_female_prominent">
        <button class="pill" data-b="1">Oui</button>
        <button class="pill" data-b="0">Non</button>
      </div>
    </div>

    <div class="field">
      <label>6. Registre glamour / pin-up ? <small>(sensuel, dénudé, séduction — cf. synergie Couleur)</small></label>
      <div class="btn-group" data-bin="h_glamour">
        <button class="pill" data-b="1">Oui (Glamour)</button>
        <button class="pill" data-b="0">Non</button>
      </div>
    </div>

    <div class="field">
      <label>7. Décor riche / détaillé ? <small>(architecture, paysage, foule, véhicule — vs fond neutre)</small></label>
      <div class="btn-group" data-bin="h_rich_decor">
        <button class="pill" data-b="1">Oui (Riche)</button>
        <button class="pill" data-b="0">Non (Sobre)</button>
      </div>
    </div>

    <div class="field">
      <label>8. Crayonné / esquisse non encré ? <small>(ou crayonné bleu / étude préparatoire)</small></label>
      <div class="btn-group" data-bin="h_is_sketch">
        <button class="pill" data-b="1">Oui (Crayonné)</button>
        <button class="pill" data-b="0">Non (Encré)</button>
      </div>
    </div>

    <div class="field">
      <label>9. Échelle de réalisme graphique <small>(1 = Caricatural → 5 = Hyper-réaliste)</small></label>
      <div class="btn-group" id="realBtns">
        <button class="pill" data-r="1">1 · Caricatural</button>
        <button class="pill" data-r="2">2 · Semi-hum.</button>
        <button class="pill" data-r="3">3 · Ligne claire / Semi-réal.</button>
        <button class="pill" data-r="4">4 · Réaliste</button>
        <button class="pill" data-r="5">5 · Hyper-réaliste</button>
      </div>
    </div>

    <div class="actions">
      <button class="btn btn-nav" onclick="goPrev()">← Préc.</button>
      <button class="btn btn-skip" onclick="saveRow(true)">Passer (illisible)</button>
      <button class="btn btn-save" onclick="saveRow(false)">Valider &amp; Suivante (Entrée) →</button>
    </div>
    <div class="kbd">Raccourci : <strong>Entrée</strong> = Valider &amp; Suivante • Mode aveugle strict (prédictions IA masquées) • Cache local instantané</div>
  </section>
</main>

<div class="modal-bg" id="scoreModal" onclick="if(event.target===this)this.style.display='none'">
  <div class="modal">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <h2 style="margin:0;color:#1F4E79;">Bilan d'Accord Humain vs IA (Qwen2.5-VL)</h2>
      <button class="btn btn-nav" onclick="document.getElementById('scoreModal').style.display='none'">Fermer</button>
    </div>
    <div id="scoreBody" style="margin-top:12px;">Calcul en cours...</div>
  </div>
</div>

<script>
let items = [];
let curIdx = 0;
let formState = {
  h_num_panels: 6, h_is_tableau: 0, h_has_bubbles: 1,
  h_is_color: 0, h_female_prominent: 0, h_glamour: 0,
  h_rich_decor: 1, h_is_sketch: 0, h_realisme: 3
};

const imgEl = document.getElementById('plateImg');
const statusEl = document.getElementById('imgStatus');

imgEl.onload = () => { statusEl.style.display = 'none'; };
imgEl.onerror = () => {
  statusEl.textContent = "Image indisponible via le cache local — cliquez sur 'Ouvrir l'original' ci-dessous ou sur 'Passer'.";
  statusEl.style.display = 'flex';
};

async function init() {
  const res = await fetch('/api/state');
  const data = await res.json();
  items = data.items;
  const firstTodo = items.findIndex(x => !x.human_done);
  curIdx = firstTodo >= 0 ? firstTodo : 0;
  bindButtons();
  render();
}

function bindButtons() {
  document.querySelectorAll('#panelBtns .pill').forEach(btn => {
    btn.onclick = () => {
      const v = parseInt(btn.dataset.v);
      document.getElementById('numPanels').value = v;
      formState.h_num_panels = v;
      formState.h_is_tableau = (v === 1) ? 1 : 0;
      refreshUI();
    };
  });
  document.querySelectorAll('[data-bin]').forEach(grp => {
    const key = grp.dataset.bin;
    grp.querySelectorAll('.pill').forEach(btn => {
      btn.onclick = () => {
        formState[key] = parseInt(btn.dataset.b);
        if (key === 'h_glamour' && formState.h_glamour === 1) formState.h_female_prominent = 1;
        refreshUI();
      };
    });
  });
  document.querySelectorAll('#realBtns .pill').forEach(btn => {
    btn.onclick = () => { formState.h_realisme = parseInt(btn.dataset.r); refreshUI(); };
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Enter' && document.getElementById('scoreModal').style.display !== 'flex') {
      e.preventDefault(); saveRow(false);
    }
  });
}

function syncPanelBtns() {
  const v = Math.max(1, Math.min(35, parseInt(document.getElementById('numPanels').value || '1')));
  formState.h_num_panels = v;
  formState.h_is_tableau = (v === 1) ? 1 : 0;
  refreshUI();
}

function refreshUI() {
  document.getElementById('numPanels').value = formState.h_num_panels;
  document.querySelectorAll('#panelBtns .pill').forEach(b => {
    b.classList.toggle('active-num', parseInt(b.dataset.v) === formState.h_num_panels);
  });
  document.querySelectorAll('[data-bin]').forEach(grp => {
    const val = formState[grp.dataset.bin];
    grp.querySelectorAll('.pill').forEach(b => {
      const bv = parseInt(b.dataset.b);
      b.classList.remove('active-yes', 'active-no');
      if (bv === val) b.classList.add(bv === 1 ? 'active-yes' : 'active-no');
    });
  });
  document.querySelectorAll('#realBtns .pill').forEach(b => {
    b.classList.toggle('active-num', parseInt(b.dataset.r) === formState.h_realisme);
  });
}

function render() {
  const doneN = items.filter(x => x.human_done).length;
  document.getElementById('progText').textContent = `${doneN} / ${items.length} annotées`;
  document.getElementById('progFill').style.width = `${(doneN / items.length) * 100}%`;

  const it = items[curIdx];
  document.getElementById('imgBox').classList.remove('zoomed');
  statusEl.textContent = "Chargement de l'image...";
  statusEl.style.display = 'flex';
  imgEl.src = `/img/${curIdx}?v=${Date.now()}`;
  document.getElementById('origLink').href = it.url_image;
  document.getElementById('lotInfo').innerHTML = `<strong>Planche ${curIdx + 1} / ${items.length}</strong> &nbsp;·&nbsp; ID: ${it.lot_uid}` + (it.human_done ? ' &nbsp;<span class="badge-ok">Déjà annotée</span>' : '');

  if (it.human_done && it.h_num_panels !== null) {
    formState = {
      h_num_panels: it.h_num_panels,
      h_is_tableau: it.h_is_tableau ?? 0,
      h_has_bubbles: it.h_has_bubbles ?? 1,
      h_is_color: it.h_is_color ?? 0,
      h_female_prominent: it.h_female_prominent ?? 0,
      h_glamour: it.h_glamour ?? 0,
      h_rich_decor: it.h_rich_decor ?? 1,
      h_is_sketch: it.h_is_sketch ?? 0,
      h_realisme: it.h_realisme ?? 3
    };
  } else {
    formState = {
      h_num_panels: 6, h_is_tableau: 0, h_has_bubbles: 1,
      h_is_color: 0, h_female_prominent: 0, h_glamour: 0,
      h_rich_decor: 1, h_is_sketch: 0, h_realisme: 3
    };
  }
  refreshUI();
}

function goPrev() { if (curIdx > 0) { curIdx--; render(); } }

async function saveRow(skip) {
  const payload = { idx: curIdx, skip: skip, ...formState };
  const res = await fetch('/api/save', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)
  });
  const updated = await res.json();
  items[curIdx] = updated.item;
  const nextTodo = items.findIndex((x, i) => i > curIdx && !x.human_done);
  if (nextTodo >= 0) { curIdx = nextTodo; render(); }
  else {
    const anyTodo = items.findIndex(x => !x.human_done);
    if (anyTodo >= 0) { curIdx = anyTodo; render(); }
    else { render(); openScore(); }
  }
}

function fmtP(p) {
  if (p === null || p === undefined) return '—';
  return p < 0.0001 ? p.toExponential(2) : p.toFixed(4);
}

async function openScore() {
  document.getElementById('scoreModal').style.display = 'flex';
  const res = await fetch('/api/score');
  const d = await res.json();
  if (d.n_annotated < 3) {
    document.getElementById('scoreBody').innerHTML = `<p>Annotez au moins 3 planches avant d'afficher le bilan (actuellement : ${d.n_annotated}).</p>`;
    return;
  }
  let html = `<p><strong>Planches annotées (hors illisibles) : N = ${d.n_annotated} / ${items.length}</strong></p>`;
  html += `<h3>Variables binaires</h3><table><tr><th>Variable</th><th>N</th><th>Accord (%)</th><th>Kappa de Cohen</th><th>F1-score</th><th>Pos. Humain / IA</th><th>p-value (Fisher)</th></tr>`;
  d.binary.forEach(r => {
    html += `<tr><td>${r.label}</td><td>${r.n}</td><td><strong>${r.accord_pct} %</strong></td><td><strong>${r.kappa ?? '—'}</strong></td><td>${r.f1}</td><td>${r.h_pos} / ${r.ai_pos}</td><td>${fmtP(r.p_value)}</td></tr>`;
  });
  html += `</table><h3>Variables numériques / ordinales</h3><table><tr><th>Variable</th><th>N</th><th>Spearman ρ</th><th>p-value</th><th>Erreur moy. (MAE)</th></tr>`;
  d.numeric.forEach(r => {
    html += `<tr><td>${r.label}</td><td>${r.n}</td><td><strong>${r.spearman ?? '—'}</strong></td><td>${fmtP(r.p_value)}</td><td>${r.mae}</td></tr>`;
  });
  html += `</table><p style="color:#636e72;font-size:12.5px;">Fichier sauvegardé : <code>validation_humaine_gold_standard.csv</code>. Vous pouvez fermer cet onglet et revenir dans le chat pour que j'intègre ces scores dans le Rapport 09 Vision !</p>`;
  document.getElementById('scoreBody').innerHTML = html;
}

init();
</script>
</body>
</html>
"""


def find_free_port(start_port=DEFAULT_PORT):
    for p in range(start_port, start_port + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


def make_handler(df_gold_ref):
    save_lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, obj, code=200):
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return

            if parsed.path == "/":
                raw = HTML_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if parsed.path == "/api/state":
                df_g = df_gold_ref["df"]
                items = []
                for _, r in df_g.iterrows():
                    d = {"lot_uid": str(r["lot_uid"]), "url_image": clean_url(r["url_image"]), "human_done": bool(r["human_done"])}
                    for c in GOLD_COLS:
                        d[c] = None if pd.isna(r[c]) else int(r[c])
                    items.append(d)
                self._send_json({"items": items})
                return

            if parsed.path == "/api/score":
                self._send_json(compute_metrics())
                return

            if parsed.path.startswith("/img/"):
                try:
                    idx = int(parsed.path.split("/img/")[1])
                except ValueError:
                    self.send_response(400)
                    self.end_headers()
                    return
                df_g = df_gold_ref["df"]
                if idx < 0 or idx >= len(df_g):
                    self.send_response(404)
                    self.end_headers()
                    return
                p = cache_path(idx)
                if not (os.path.exists(p) and os.path.getsize(p) > 500):
                    _, ok, _ = fetch_one_image(idx, df_g.iloc[idx]["url_image"])
                    if not ok:
                        msg = b"Image indisponible"
                        self.send_response(502)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(len(msg)))
                        self.end_headers()
                        self.wfile.write(msg)
                        return
                with open(p, "rb") as f:
                    data = f.read()
                ctype = detect_mime(data)
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "max-age=86400")
                self.end_headers()
                self.wfile.write(data)
                return

            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            if self.path == "/api/save":
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                idx = int(body["idx"])
                with save_lock:
                    df_g = df_gold_ref["df"]
                    df_g.at[idx, "human_done"] = True
                    if body.get("skip"):
                        for c in GOLD_COLS:
                            df_g.at[idx, c] = np.nan
                    else:
                        for c in GOLD_COLS:
                            df_g.at[idx, c] = int(body[c])
                    df_g.to_csv(GOLD_CSV, index=False, encoding="utf-8")
                    r = df_g.iloc[idx]
                    item = {"lot_uid": str(r["lot_uid"]), "url_image": clean_url(r["url_image"]), "human_done": bool(r["human_done"])}
                    for c in GOLD_COLS:
                        item[c] = None if pd.isna(r[c]) else int(r[c])
                self._send_json({"ok": True, "item": item})
                return
            self.send_response(404)
            self.end_headers()

    return Handler


def print_cli_score():
    m = compute_metrics()
    print(f"\n=== AUDIT DE FIABILITE HUMAIN vs IA (N = {m['n_annotated']} planches) ===")
    if m["binary"]:
        print(pd.DataFrame(m["binary"]).to_string(index=False))
    if m["numeric"]:
        print("\n--- Variables numeriques / ordinales ---")
        print(pd.DataFrame(m["numeric"]).to_string(index=False))


def main():
    force_reset = "--reset" in sys.argv
    df_g = ensure_gold_csv(force_reset=force_reset)
    if "--score" in sys.argv:
        print_cli_score()
        return

    ok_n, fails = prefetch_all_images(df_g)
    if "--prefetch" in sys.argv or "--init-only" in sys.argv:
        print(f"Pret : {len(df_g)} planches ({ok_n} images en cache local, {int(df_g['human_done'].sum())} deja annotees).")
        return

    port = find_free_port(DEFAULT_PORT)
    df_gold_ref = {"df": df_g}
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(df_gold_ref))
    url = f"http://127.0.0.1:{port}/"
    print("=" * 74)
    print(f"OUTIL D'ANNOTATION HUMAINE EN AVEUGLE LANCE : {url}")
    print(f"Images en cache local : {ok_n} / {len(df_g)} (affichage instantane)")
    print(f"Progression actuelle  : {int(df_g['human_done'].sum())} / {len(df_g)} planches")
    print(f"Sauvegarde auto       : {GOLD_CSV}")
    print("Appuyez sur Ctrl+C dans ce terminal pour arreter le serveur.")
    print("=" * 74, flush=True)
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrete proprement. Vos reponses sont sauvegardees.")


if __name__ == "__main__":
    main()
