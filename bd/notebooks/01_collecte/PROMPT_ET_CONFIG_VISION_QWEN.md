# Configuration et Prompt Exact — Extraction Visuelle par Ordinateur (`Qwen2.5-VL-3B-Instruct`)

Ce document consigne la configuration exacte et le prompt utilisés dans [`Pipeline_Vision_Planches_BD_Colab.ipynb`](Pipeline_Vision_Planches_BD_Colab.ipynb) pour produire `planches_vision_features.parquet`.

---

## 1. Paramètres du modèle et de l'inférence (Google Colab GPU)

* **Modèle open-source :** `Qwen/Qwen2.5-VL-3B-Instruct` (Hugging Face, `Qwen2_5_VLForConditionalGeneration` + `AutoProcessor`)
* **Précision & attention :** `torch.bfloat16` (ou `torch.float16` selon GPU), `attn_implementation="sdpa"`, `device_map="auto"`, `model.eval()`
* **Prétraitement image :**
  * Téléchargement RGB et redimensionnement conservant le ratio : `img.thumbnail((640, 640))`
  * Résolution processeur : `TARGET_SIZE = {"shortest_edge": 200 * 28 * 28, "longest_edge": 384 * 28 * 28}`
  * Padding tokenizer : `padding_side = "left"`
* **Décodage déterministe (température nulle) :**
  * `do_sample=False`
  * `max_new_tokens=220`
* **Traitement par lots & sauvegardes :** `DOWNLOAD_WORKERS = 8`, `CHECKPOINT_EVERY = 100` (sauvegarde atomique Parquet), parsing JSON strict (`sanitize_v2_json`).

---

## 2. Prompt exact (`PROMPT_VISION_V2`)

```text
Tu es un expert en bande dessinée. Analyse cette planche originale de BD et réponds UNIQUEMENT par un objet JSON valide (sans texte ni markdown autour) avec ces 15 clés exactes :
{"num_panels": entier (nombre exact de cases délimitées, 1 si pleine page sans découpage), "is_planche_tableau": booléen (true si 1 seule case / pleine page / splash page), "has_large_panel": booléen (true si une case occupe plus de 40% de la surface), "has_speech_bubbles": booléen (true si des bulles de dialogue sont visibles), "num_bubbles": entier (nombre estimé de bulles de texte, 0 si aucune), "is_color": booléen (true si couleur, false si noir et blanc / encre de Chine), "has_female_character": booléen (true si au moins un personnage féminin est visible), "female_is_prominent": booléen (true si un personnage féminin est au premier plan / sujet central), "is_glamour_or_pinup": booléen (true si mise en scène charme, sensuelle ou pin-up), "has_main_hero_closeup": booléen (true si le héros / personnage principal est bien visible au premier plan), "style_realisme_score": entier de 1 à 5 (1=très caricatural/humour, 2=ligne claire/semi-caricatural, 3=semi-réaliste, 4=réaliste classique, 5=hyper-réaliste/peinture), "has_rich_decor": booléen (true si décors/arrière-plans riches et détaillés), "is_sketch_or_unfinished": booléen (true si crayonné, esquisse ou étude non encrée, false si planche achevée), "is_standalone_gag": booléen (true si planche gag autonome en 1 page type Gaston/Achille Talon), "is_opening_plate_or_title": booléen (true si planche d'ouverture avec grand titre ou bandeau-titre en haut)}
```

---

## 3. Tri méthodologique après audit humain en aveugle (`validation_humaine_gold_standard.csv`, `NB 06`)

* **Périmètre certifié :** `11 027` planches propres sur 5 maisons (exclusion des `2 933` lots *Coutau-Bégarie* affectés par un séparateur double URL `|`).
* **6 variables auditées et validées, retenues dans les régressions principales (`NB 06` & `NB 08`) :** `num_panels`, `has_speech_bubbles`, `is_color`, `female_is_prominent`, `is_glamour_or_pinup`, `is_sketch_or_unfinished`.
* **1 variable auditée à faible variance (non retenue en modèle principal) :** `style_realisme_score`.
* **4 variables complémentaires non auditées à la main (écartées des conclusions validées) :** `num_bubbles` (test secondaire uniquement), `has_main_hero_closeup` (non identifiable de manière certifiée sans connaissance des séries), `is_opening_plate_or_title`, `is_standalone_gag`.
* **4 variables écartées comme artefacts après audit humain :** `is_planche_tableau` ($\kappa = 0{,}015$), `has_large_panel` (`0,1 %`), `has_female_character` (`95,4 %`), `has_rich_decor` ($\kappa = 0{,}106$, $p = 0{,}675$).
