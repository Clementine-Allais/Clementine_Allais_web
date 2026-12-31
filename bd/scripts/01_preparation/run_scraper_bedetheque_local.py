import os
import sys
import re
import json
import time
import ctypes
import random
import signal
import asyncio
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from curl_cffi.requests import AsyncSession
from bs4 import BeautifulSoup
import pandas as pd

# Empêcher Windows de se mettre en veille pendant le téléchargement
def set_keep_awake(enable=True):
    if os.name == "nt":
        try:
            ES_CONTINUOUS = 0x80000000
            ES_SYSTEM_REQUIRED = 0x00000001
            if enable:
                ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
            else:
                ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
        except Exception:
            pass

BASE_DRIVE_DIR = Path(r"data\05_references_externes")
BASE_DRIVE_DIR.mkdir(parents=True, exist_ok=True)

INDEX_FILE = BASE_DRIVE_DIR / "index_auteurs_bedetheque.parquet"
CHECKPOINT_FILE = BASE_DRIVE_DIR / "checkpoint_auteurs_bedetheque.jsonl"
ERROR_LOG_FILE = BASE_DRIVE_DIR / "transient_errors_bedetheque.jsonl"
LIVE_STATUS_JSON = BASE_DRIVE_DIR / "live_status.json"
PID_FILE = BASE_DRIVE_DIR / "scraper.pid"
LIVE_DASHBOARD_HTML = Path(r"progression_scraping_bedetheque.html")

def ensure_single_instance():
    if PID_FILE.exists():
        try:
            old_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if old_pid != os.getpid():
                os.kill(old_pid, signal.SIGTERM)
                time.sleep(0.5)
        except Exception:
            pass
    try:
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass

RE_INT = re.compile(r"\d+")
RE_YEAR = re.compile(r"\b(1[789]\d{2}|20\d{2})\b")
RE_DATE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")
RE_AUTEUR_ID = re.compile(r"auteur-(\d+)-BD-")

def parse_int_clean(text):
    if not text:
        return 0
    digits = "".join(RE_INT.findall(str(text)))
    return int(digits) if digits else 0

def parse_author_html(html_bytes, url, index_id, fallback_name=None):
    primary_id = int(index_id)
    if html_bytes:
        idx_start = html_bytes.find(b'<section class="bdt-auh')
        if idx_start != -1:
            idx_end = html_bytes.find(b'<footer', idx_start)
            html_slice = html_bytes[idx_start:idx_end] if idx_end != -1 else html_bytes[idx_start:]
        else:
            html_slice = html_bytes
        soup = BeautifulSoup(html_slice, "lxml")
    else:
        soup = None
    auh = soup.select_one("section.bdt-auh") if soup else None

    if not auh:
        return {
            "id_auteur": primary_id,
            "id_auteur_page": primary_id,
            "url": str(url or ""),
            "nom_affiche": str(fallback_name or ""),
            "nom": None, "prenom": None, "pseudo": None,
            "roles": "", "is_dessinateur": False, "is_scenariste": False, "is_coloriste": False,
            "has_photo": False, "pays": None,
            "date_naissance": None, "annee_naissance": None,
            "date_deces": None, "annee_deces": None, "est_decede": False,
            "activite_debut": None, "activite_fin": None, "site_web": None,
            "voir_aussi_ids": "[]", "voir_aussi_noms": "", "nb_voir_aussi": 0,
            "bio_length_words": 0, "bio_length_chars": 0, "bio_text": "",
            "nb_series_stats": 0, "nb_abonnes_bdgest": 0, "nb_albums_collectionnes": 0,
            "hall_of_fame_cat": None, "hall_of_fame_annee": None, "is_hall_of_fame": False,
            "nb_series_principales_total": 0, "nb_series_meres": 0, "nb_reeditions_declinaisons": 0,
            "nb_series_dessin": 0, "nb_series_scenario": 0, "nb_series_couleurs": 0,
            "nb_series_fr": 0, "nb_series_etranger": 0,
            "nb_series_trophees": 0, "max_palier_collectionneurs": 0,
            "nb_collaborations": 0, "nb_monographies_etudes": 0,
            "status": "not_found_or_invalid"
        }

    # 1. En-tête & Rôles
    h1 = auh.select_one(".bdt-auh-name h1")
    nom_affiche = h1.get_text(strip=True) if h1 else str(fallback_name or "")

    roles = [tag.get_text(strip=True) for tag in auh.select(".bdt-auh-roles .bdt-tag")]
    roles_lower = [r.lower() for r in roles]
    is_dessinateur = any("dessin" in r for r in roles_lower)
    is_scenariste = any("scénar" in r or "scenar" in r for r in roles_lower)
    is_coloriste = any("color" in r for r in roles_lower)

    photo_a = auh.select_one(".bdt-auh-photo a.bdt-img")
    has_photo = bool(photo_a and "is-absente" not in (photo_a.get("class") or []))

    # 2. État Civil, Dates, Nationalité & Liens 'Voir aussi'
    id_auteur_page = primary_id
    nom, prenom, pseudo = None, None, None
    date_naissance, annee_naissance, pays = None, None, None
    date_deces, annee_deces = None, None
    activite_debut, activite_fin, site_web = None, None, None
    voir_aussi_ids, voir_aussi_noms = [], []

    facts_div = auh.select_one(".bdt-auh-facts")
    if facts_div:
        country_span = facts_div.select_one(".bdt-country")
        if country_span:
            pays = country_span.get_text(strip=True)

        for dt in facts_div.select("dt"):
            key = dt.get_text(strip=True).lower()
            dd = dt.find_next_sibling("dd")
            if not dd:
                continue
            val_text = dd.get_text(" ", strip=True)

            if "identifiant" in key:
                parsed_id = parse_int_clean(val_text)
                if parsed_id:
                    id_auteur_page = parsed_id
            elif key == "nom":
                nom = val_text
            elif "prénom" in key or "prenom" in key:
                prenom = val_text
            elif "pseudo" in key:
                pseudo = val_text
            elif "naissance" in key:
                m_date = RE_DATE.search(val_text)
                if m_date:
                    date_naissance = m_date.group(1)
                m_year = RE_YEAR.search(val_text)
                if m_year:
                    annee_naissance = int(m_year.group(1))
            elif "décès" in key or "deces" in key:
                m_date = RE_DATE.search(val_text)
                if m_date:
                    date_deces = m_date.group(1)
                m_year = RE_YEAR.search(val_text)
                if m_year:
                    annee_deces = int(m_year.group(1))
            elif "pays" in key and not pays:
                pays = val_text
            elif "activité" in key or "activite" in key:
                years = [int(y) for y in RE_YEAR.findall(val_text)]
                if len(years) >= 1:
                    activite_debut = years[0]
                if len(years) >= 2:
                    activite_fin = years[1]
            elif "voir aussi" in key:
                for a in dd.select("a[href]"):
                    a_name = a.get_text(strip=True)
                    a_href = a.get("href", "")
                    m_id = RE_AUTEUR_ID.search(a_href)
                    if a_name:
                        voir_aussi_noms.append(a_name)
                    if m_id:
                        voir_aussi_ids.append(int(m_id.group(1)))
            elif "site" in key:
                a_site = dd.select_one("a[href]")
                site_web = a_site.get("href") if a_site else val_text

    # 3. Statistiques Communauté BDGest & Panthéon (Hall of Fame)
    nb_series_stats, nb_abonnes_bdgest, nb_albums_collectionnes = 0, 0, 0
    hall_of_fame_cat, hall_of_fame_annee = None, None

    stats_div = auh.select_one(".bdt-auh-stats")
    if stats_div:
        for stat in stats_div.select(".bdt-stat"):
            b_tag = stat.select_one("b")
            sm_tag = stat.select_one("small")
            if b_tag and sm_tag:
                num_val = parse_int_clean(b_tag.get_text(strip=True))
                label = sm_tag.get_text(strip=True).lower()
                if "série" in label or "serie" in label:
                    nb_series_stats = num_val
                elif "abonné" in label or "abonne" in label:
                    nb_abonnes_bdgest = num_val
                elif "album" in label:
                    nb_albums_collectionnes = num_val

        award_a = stats_div.select_one("a.bdt-award")
        if award_a:
            b_aw = award_a.select_one(".bdt-award-txt b")
            em_aw = award_a.select_one(".bdt-award-txt em")
            hall_of_fame_cat = b_aw.get_text(strip=True) if b_aw else "Hall of Fame"
            if em_aw:
                parsed_hof_yr = parse_int_clean(em_aw.get_text(strip=True))
                hall_of_fame_annee = parsed_hof_yr if parsed_hof_yr else None

    # 4. Biographie complète
    bio_div = soup.select_one("section.bdt-auteur-bio div.bdt-bio")
    if bio_div:
        bio_text = re.sub(r"\s+", " ", bio_div.get_text(" ", strip=True)).strip()
    else:
        bio_text = ""

    bio_length_words = len(bio_text.split()) if bio_text else 0
    bio_length_chars = len(bio_text)

    # 5. Bibliographie détaillée
    nb_series_principales_total = 0
    nb_series_meres = 0
    nb_reeditions_declinaisons = 0
    nb_series_dessin = 0
    nb_series_scenario = 0
    nb_series_couleurs = 0
    nb_series_fr = 0
    nb_series_etranger = 0
    nb_series_trophees = 0
    max_palier_collectionneurs = 0
    nb_collaborations = 0
    nb_monographies_etudes = 0

    for table in soup.select("section.bdt-auteur-biblio table.bdt-biblio"):
        cap = table.select_one("caption")
        cap_text = cap.get_text(" ", strip=True).lower() if cap else ""
        rows = [
            tr for tr in table.select("tbody tr")
            if "bdt-biblio-more" not in (tr.get("class") or [])
        ]

        if "principale" in cap_text:
            nb_series_principales_total = len(rows)
            for tr in rows:
                classes = tr.get("class") or []
                if "bdt-biblio-enfant" in classes:
                    nb_reeditions_declinaisons += 1
                else:
                    nb_series_meres += 1

                roles_attr = (tr.get("data-roles") or "").split()
                if "d" in roles_attr:
                    nb_series_dessin += 1
                if "s" in roles_attr:
                    nb_series_scenario += 1
                if "c" in roles_attr:
                    nb_series_couleurs += 1

                lang_attr = (tr.get("data-langue") or "").lower()
                if lang_attr == "fr":
                    nb_series_fr += 1
                elif lang_attr:
                    nb_series_etranger += 1

                trophy_i = tr.select_one("td.trophee i.fa-trophy")
                if trophy_i:
                    nb_series_trophees += 1
                    t_title = trophy_i.get("title", "")
                    m_coll = re.search(r"([\d\s]+)\+\s*collectionneurs", t_title)
                    if m_coll:
                        palier = parse_int_clean(m_coll.group(1))
                        if palier > max_palier_collectionneurs:
                            max_palier_collectionneurs = palier

        elif "collaboration" in cap_text:
            nb_collaborations = len(rows)
        elif "document" in cap_text or "monographie" in cap_text or "biographie" in cap_text:
            nb_monographies_etudes = len(rows)

    return {
        "id_auteur": primary_id,
        "id_auteur_page": id_auteur_page,
        "url": str(url or ""),
        "nom_affiche": nom_affiche,
        "nom": nom,
        "prenom": prenom,
        "pseudo": pseudo,
        "roles": "|".join(roles),
        "is_dessinateur": is_dessinateur,
        "is_scenariste": is_scenariste,
        "is_coloriste": is_coloriste,
        "has_photo": has_photo,
        "pays": pays,
        "date_naissance": date_naissance,
        "annee_naissance": annee_naissance,
        "date_deces": date_deces,
        "annee_deces": annee_deces,
        "est_decede": bool(date_deces or annee_deces),
        "activite_debut": activite_debut,
        "activite_fin": activite_fin,
        "site_web": site_web,
        "voir_aussi_ids": json.dumps(voir_aussi_ids),
        "voir_aussi_noms": "|".join(voir_aussi_noms),
        "nb_voir_aussi": len(voir_aussi_ids),
        "bio_length_words": bio_length_words,
        "bio_length_chars": bio_length_chars,
        "bio_text": bio_text,
        "nb_series_stats": nb_series_stats,
        "nb_abonnes_bdgest": nb_abonnes_bdgest,
        "nb_albums_collectionnes": nb_albums_collectionnes,
        "hall_of_fame_cat": hall_of_fame_cat,
        "hall_of_fame_annee": hall_of_fame_annee,
        "is_hall_of_fame": bool(hall_of_fame_cat),
        "nb_series_principales_total": nb_series_principales_total,
        "nb_series_meres": nb_series_meres,
        "nb_reeditions_declinaisons": nb_reeditions_declinaisons,
        "nb_series_dessin": nb_series_dessin,
        "nb_series_scenario": nb_series_scenario,
        "nb_series_couleurs": nb_series_couleurs,
        "nb_series_fr": nb_series_fr,
        "nb_series_etranger": nb_series_etranger,
        "nb_series_trophees": nb_series_trophees,
        "max_palier_collectionneurs": max_palier_collectionneurs,
        "nb_collaborations": nb_collaborations,
        "nb_monographies_etudes": nb_monographies_etudes,
        "status": "ok"
    }

CONCURRENCY = 6
CHECKPOINT_EVERY = 100

def load_jsonl_checkpoint(jsonl_path):
    records = {}
    if not jsonl_path.exists():
        return records
    with open(jsonl_path, "r", encoding="utf-8", errors="replace") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                aid = obj.get("id_auteur")
                if aid is not None:
                    records[int(aid)] = obj
            except json.JSONDecodeError:
                print(f"⚠️ Ligne {line_num} tronquée ignorée dans {jsonl_path.name} (reprise propre).", flush=True)
    return records

def append_jsonl_checkpoint(jsonl_path, rows):
    if not rows:
        return
    with open(jsonl_path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass

def update_live_dashboard(total_done, total_target, nb_dess, speed, eta_min, recent_authors, is_finished=False):
    pct = (total_done / max(1, total_target)) * 100.0
    rem = max(0, total_target - total_done)
    now_str = time.strftime("%H:%M:%S")
    status_data = {
        "timestamp": now_str,
        "total_done": total_done,
        "total_target": total_target,
        "remaining": rem,
        "percent": round(pct, 2),
        "nb_dessinateurs": nb_dess,
        "speed_pages_per_sec": round(speed, 2),
        "eta_minutes": round(eta_min, 1),
        "recent_authors": recent_authors[-8:],
        "is_finished": is_finished,
    }
    try:
        tmp_json = LIVE_STATUS_JSON.with_suffix(".json.tmp")
        tmp_json.write_text(json.dumps(status_data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_json, LIVE_STATUS_JSON)
    except Exception:
        pass

    recent_rows_html = "".join(
        f"<tr><td>#{a['id']}</td><td><b>{a['nom']}</b></td><td>{a['roles']}</td><td>{a['pays']}</td><td>{a['series']} séries / {a['words']} mots</td></tr>"
        for a in reversed(recent_authors[-8:])
    )
    badge = "✅ TERMINÉ" if is_finished else "🟢 EN COURS (TEMPS RÉEL — HTTP/2 CHROME)"
    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="3">
<title>Progression Scraping Bédéthèque — Temps Réel</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 28px; }}
  .card {{ max-width: 880px; margin: 0 auto; background: #1e293b; border-radius: 14px; padding: 28px; box-shadow: 0 10px 30px rgba(0,0,0,0.4); border: 1px solid #334155; }}
  .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; }}
  h1 {{ font-size: 1.4rem; margin: 0; color: #f1f5f9; }}
  .badge {{ background: #059669; color: white; padding: 6px 14px; border-radius: 999px; font-weight: 600; font-size: 0.85rem; }}
  .progress-wrap {{ background: #0f172a; border-radius: 999px; height: 28px; overflow: hidden; border: 1px solid #334155; margin: 18px 0; }}
  .progress-bar {{ background: linear-gradient(90deg, #3b82f6, #10b981); height: 100%; width: {pct:.2f}%; transition: width 0.4s ease; display: flex; align-items: center; justify-content: flex-end; padding-right: 12px; box-sizing: border-box; font-weight: 700; font-size: 0.85rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 22px; }}
  .stat {{ background: #0f172a; padding: 14px 16px; border-radius: 10px; border: 1px solid #334155; }}
  .stat-label {{ font-size: 0.78rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.04em; }}
  .stat-val {{ font-size: 1.45rem; font-weight: 700; margin-top: 4px; color: #38bdf8; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; margin-top: 10px; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid #334155; }}
  th {{ color: #94a3b8; font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }}
  .footer {{ margin-top: 16px; font-size: 0.8rem; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>🎨 Scraper Bédéthèque — Suivi en Temps Réel</h1>
      <span class="badge">{badge} — MàJ {now_str}</span>
    </div>
    <div class="progress-wrap">
      <div class="progress-bar">{pct:.1f}%</div>
    </div>
    <div class="grid">
      <div class="stat">
        <div class="stat-label">Auteurs Traités</div>
        <div class="stat-val">{total_done:,} / {total_target:,}</div>
      </div>
      <div class="stat">
        <div class="stat-label">Dessinateurs Identifiés</div>
        <div class="stat-val" style="color:#4ade80;">{nb_dess:,}</div>
      </div>
      <div class="stat">
        <div class="stat-label">Vitesse Actuelle</div>
        <div class="stat-val" style="color:#facc15;">{speed:.1f} p/s</div>
      </div>
      <div class="stat">
        <div class="stat-label">Temps Restant Estimé</div>
        <div class="stat-val" style="color:#f472b6;">{eta_min:.1f} min</div>
      </div>
    </div>
    <h3 style="margin: 0 0 8px 0; font-size: 0.95rem; color: #cbd5e1;">Dernières fiches extraites en direct :</h3>
    <table>
      <thead><tr><th>ID</th><th>Auteur</th><th>Rôles</th><th>Pays</th><th>Bibliographie & Bio</th></tr></thead>
      <tbody>{recent_rows_html}</tbody>
    </table>
    <div class="footer">
      <span>Fichier Checkpoint : data/05_references_externes/checkpoint_auteurs_bedetheque.jsonl (sauvegarde toutes les 100 fiches)</span>
      <span>Rafraîchissement auto : 3s</span>
    </div>
  </div>
</body>
</html>"""
    try:
        tmp_html = LIVE_DASHBOARD_HTML.with_suffix(".html.tmp")
        tmp_html.write_text(html, encoding="utf-8")
        os.replace(tmp_html, LIVE_DASHBOARD_HTML)
    except Exception:
        pass

def save_parquet_atomic(df, target_path):
    tmp_path = target_path.with_suffix(".parquet.tmp")
    df.to_parquet(tmp_path, index=False)
    os.replace(tmp_path, target_path)

def consolidate_and_export_datasets():
    records = load_jsonl_checkpoint(CHECKPOINT_FILE)
    if not records:
        print("⚠️ Aucune donnée trouvée dans le checkpoint.", flush=True)
        return None, None

    df_all = pd.DataFrame(list(records.values())).sort_values("id_auteur").reset_index(drop=True)
    print(f"📊 Consolidation finale : {len(df_all):,} auteurs uniques chargés depuis le checkpoint.", flush=True)

    lookup = {}
    for row in df_all[["id_auteur", "nom_affiche", "nom", "prenom", "date_naissance", "annee_naissance", "bio_length_words"]].to_dict("records"):
        lookup[int(row["id_auteur"])] = row

    def norm_str(val):
        if not val or pd.isna(val):
            return ""
        return str(val).strip().lower()

    alias_ids_col, alias_noms_col = [], []
    collectif_ids_col, collectif_noms_col = [], []
    bio_max_alias_col, bio_sum_alias_col = [], []

    for row in df_all.to_dict("records"):
        my_nom = norm_str(row.get("nom"))
        my_prenom = norm_str(row.get("prenom"))
        my_dob = norm_str(row.get("date_naissance"))
        my_yob = row.get("annee_naissance")
        my_bio_words = int(row.get("bio_length_words") or 0)

        try:
            linked_ids = json.loads(row.get("voir_aussi_ids") or "[]")
        except Exception:
            linked_ids = []

        same_person_ids, same_person_noms = [], []
        other_group_ids, other_group_noms = [], []
        max_bio = my_bio_words
        sum_bio = my_bio_words

        for lid in linked_ids:
            target = lookup.get(int(lid))
            if not target:
                continue
            t_nom = norm_str(target.get("nom"))
            t_prenom = norm_str(target.get("prenom"))
            t_dob = norm_str(target.get("date_naissance"))
            t_yob = target.get("annee_naissance")
            t_name_disp = target.get("nom_affiche") or str(lid)
            t_bio_words = int(target.get("bio_length_words") or 0)

            same_full_civil_name = bool(my_nom and my_prenom and my_nom == t_nom and my_prenom == t_prenom)
            dob_conflict = bool(my_dob and t_dob and my_dob != t_dob)
            yob_conflict = bool(
                my_yob is not None and not pd.isna(my_yob)
                and t_yob is not None and not pd.isna(t_yob)
                and int(my_yob) != int(t_yob)
            )

            if same_full_civil_name and not dob_conflict and not yob_conflict:
                same_person_ids.append(int(lid))
                same_person_noms.append(t_name_disp)
                if t_bio_words > max_bio:
                    max_bio = t_bio_words
                sum_bio += t_bio_words
            else:
                other_group_ids.append(int(lid))
                other_group_noms.append(t_name_disp)

        alias_ids_col.append(json.dumps(same_person_ids))
        alias_noms_col.append("|".join(same_person_noms))
        collectif_ids_col.append(json.dumps(other_group_ids))
        collectif_noms_col.append("|".join(other_group_noms))
        bio_max_alias_col.append(max_bio)
        bio_sum_alias_col.append(sum_bio)

    df_all["alias_meme_personne_ids"] = alias_ids_col
    df_all["alias_meme_personne_noms"] = alias_noms_col
    df_all["has_pseudonyme_lie"] = [len(json.loads(x)) > 0 for x in alias_ids_col]
    df_all["collectifs_studios_ids"] = collectif_ids_col
    df_all["collectifs_studios_noms"] = collectif_noms_col
    df_all["appartient_collectif_studio"] = [len(json.loads(x)) > 0 for x in collectif_ids_col]
    df_all["bio_length_words_max_alias"] = bio_max_alias_col
    df_all["bio_length_words_sum_alias"] = bio_sum_alias_col

    df_dessinateurs = df_all[df_all["is_dessinateur"] == True].copy().reset_index(drop=True)

    out_dess_pq = BASE_DRIVE_DIR / "dessinateurs_bedetheque.parquet"
    out_dess_csv = BASE_DRIVE_DIR / "dessinateurs_bedetheque.csv"
    out_all_pq = BASE_DRIVE_DIR / "auteurs_bedetheque_complet.parquet"

    save_parquet_atomic(df_dessinateurs, out_dess_pq)
    save_parquet_atomic(df_all, out_all_pq)
    df_dessinateurs.to_csv(out_dess_csv, index=False, encoding="utf-8-sig")

    print(f"✅ Base Dessinateurs sauvegardée : {len(df_dessinateurs):,} dessinateurs -> {out_dess_pq}", flush=True)
    print(f"✅ Export CSV Dessinateurs      : {out_dess_csv}", flush=True)
    print(f"✅ Base Complète (tous rôles)   : {len(df_all):,} auteurs -> {out_all_pq}", flush=True)
    return df_dessinateurs, df_all

async def fetch_raw_async(session, sem, item):
    url = item["url"]
    for attempt in range(4):
        async with sem:
            try:
                r = await session.get(url, timeout=15)
                if r.status_code == 200:
                    return ("ok", r.content, item)
                elif r.status_code == 404:
                    return ("ok", b"", item)
                status_code = r.status_code
            except Exception:
                status_code = -1

        if status_code in (403, 429, 503):
            await asyncio.sleep(6.0 * (attempt + 1) + random.uniform(0.3, 1.0))
        else:
            await asyncio.sleep(1.0 * (attempt + 1) + random.uniform(0.2, 0.5))
    return ("transient_error", b"", item)

async def run_scraping_pipeline_async():
    ensure_single_instance()
    set_keep_awake(True)
    try:
        df_idx = pd.read_parquet(INDEX_FILE)
        done_records = load_jsonl_checkpoint(CHECKPOINT_FILE)
        done_ids = set(done_records.keys())

        total_target = len(df_idx)
        remaining_items = [
            row for row in df_idx.to_dict("records")
            if int(row["id_auteur"]) not in done_ids
        ]

        nb_dess_already = sum(1 for r in done_records.values() if r.get("is_dessinateur"))
        print("━" * 85, flush=True)
        print(
            f"📊 ÉTAT DU CHECKPOINT : {len(done_ids):,} / {total_target:,} auteurs déjà présents "
            f"({len(done_ids)/max(1,total_target)*100:.1f}%) | 🎨 {nb_dess_already:,} Dessinateurs",
            flush=True,
        )
        print(f"▶️ Reste à scraper : {len(remaining_items):,} auteurs (Multiplexage HTTP/2 Chrome).", flush=True)
        print(f"🌐 Tableau de bord Temps Réel : {LIVE_DASHBOARD_HTML}", flush=True)
        print("━" * 85, flush=True)

        recent_authors = []
        update_live_dashboard(len(done_ids), total_target, nb_dess_already, 0.0, 0.0, recent_authors, is_finished=(len(remaining_items) == 0))

        if not remaining_items:
            print("✅ Tous les auteurs sont déjà scrapés ! Lancement de la consolidation finale...", flush=True)
            consolidate_and_export_datasets()
            return

        buffer_rows = []
        transient_failures = []
        start_ts = time.time()
        completed_in_session = 0
        new_dessinateurs = 0

        sem = asyncio.Semaphore(CONCURRENCY)
        BATCH_SIZE = 25

        async with AsyncSession(impersonate="chrome") as session:
            for batch_start in range(0, len(remaining_items), BATCH_SIZE):
                batch = remaining_items[batch_start : batch_start + BATCH_SIZE]
                # Étape A : Téléchargement HTTP/2 pur (aucun blocage CPU pendant le gather)
                raw_results = await asyncio.gather(*(fetch_raw_async(session, sem, item) for item in batch))

                # Étape B : Parsing HTML hors de la boucle réseau
                for status, content_bytes, item in raw_results:
                    if status == "ok":
                        aid = int(item["id_auteur"])
                        url = item["url"]
                        name = item["nom_index"]
                        payload = parse_author_html(content_bytes, url, aid, name)
                        buffer_rows.append(payload)
                        completed_in_session += 1
                        if payload.get("is_dessinateur"):
                            new_dessinateurs += 1

                        recent_authors.append({
                            "id": payload.get("id_auteur"),
                            "nom": payload.get("nom_affiche") or "?",
                            "roles": payload.get("roles") or "-",
                            "pays": payload.get("pays") or "-",
                            "series": payload.get("nb_series_meres") or 0,
                            "words": payload.get("bio_length_words") or 0,
                        })
                        if len(recent_authors) > 15:
                            recent_authors = recent_authors[-15:]
                    else:
                        transient_failures.append({
                            "id_auteur": int(item["id_auteur"]),
                            "url": item["url"],
                            "nom_index": item["nom_index"],
                        })

                if len(buffer_rows) >= CHECKPOINT_EVERY:
                    append_jsonl_checkpoint(CHECKPOINT_FILE, buffer_rows)
                    buffer_rows.clear()

                elapsed = max(0.001, time.time() - start_ts)
                speed = completed_in_session / elapsed
                total_now = len(done_ids) + completed_in_session
                rem_count = len(remaining_items) - completed_in_session
                eta_min = (rem_count / max(0.1, speed)) / 60.0
                update_live_dashboard(
                    total_now,
                    total_target,
                    nb_dess_already + new_dessinateurs,
                    speed,
                    eta_min,
                    recent_authors,
                    is_finished=False,
                )

                if completed_in_session % 200 < BATCH_SIZE or completed_in_session == len(remaining_items):
                    pct = total_now / total_target * 100
                    print(
                        f"[{time.strftime('%H:%M:%S')}] ✅ {total_now:,} / {total_target:,} ({pct:.1f}%) "
                        f"| 🎨 {nb_dess_already + new_dessinateurs:,} dessinateurs "
                        f"| ⚡ {speed:.1f} pages/s | ⏳ ETA: {eta_min:.1f} min",
                        flush=True,
                    )

            if buffer_rows:
                append_jsonl_checkpoint(CHECKPOINT_FILE, buffer_rows)
                buffer_rows.clear()

            if transient_failures:
                print(f"⏳ Rattrapage automatique de {len(transient_failures)} fiches en timeout...", flush=True)
                await asyncio.sleep(5)
                recovered, still_failed = [], []
                for item in transient_failures:
                    status, content_bytes, _ = await fetch_raw_async(session, sem, item)
                    if status == "ok":
                        recovered.append(parse_author_html(content_bytes, item["url"], int(item["id_auteur"]), item["nom_index"]))
                    else:
                        still_failed.append(item)
                if recovered:
                    append_jsonl_checkpoint(CHECKPOINT_FILE, recovered)
                if still_failed:
                    append_jsonl_checkpoint(ERROR_LOG_FILE, still_failed)
                    print(f"⚠️ {len(still_failed)} fiches injoignables enregistrées dans {ERROR_LOG_FILE.name}.", flush=True)

        print("🎉 Scraping intégral terminé ! Génération des tables finales Parquet & CSV...", flush=True)
        consolidate_and_export_datasets()
        update_live_dashboard(
            total_target,
            total_target,
            nb_dess_already + new_dessinateurs,
            0.0,
            0.0,
            recent_authors,
            is_finished=True,
        )
    finally:
        set_keep_awake(False)

if __name__ == "__main__":
    asyncio.run(run_scraping_pipeline_async())
