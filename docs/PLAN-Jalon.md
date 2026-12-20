---
tags: [pedali, plan, jalon1]
date: 2026-11-23
---
# PLAN — Jalon 1 (mis à jour le 23/11/2026)

> Suivi : [[01 - Journal]] · Git : [[Git]] · Retour : [[Pedali - Accueil]]
> Plan d'origine (22/11) : [[00 - Plan Jalon 1]]

États : **fait** / **à faire** / **bloqué** / **à confirmer (utilisateur)**.
Commandes en PowerShell 5.1 (pas de `&&`).

## Étape 1 — Vérification de l'état réel (23/11) — fait

```powershell
docker compose ps          # KO : moteur Docker Desktop arrêté
git status -uall ; git log --oneline ; git remote -v
```

Résultat constaté :
- Docker Desktop **arrête** → cluster non vérifiable aujourd'hui.
- Branche **`main`** (pas `master`), **1 commit** `65bacaa` déjà poussé sur `origin`.
- `origin` = `https://github.com/benhajar005-blip/Projet-cosyst-me-Big-Data-2.git` (HTTPS, pas SSH).
- Working tree : `REPORT.md` modifié + `docs/rapport/` non suivi.

## Étape 2 — Docker Desktop / cluster — à faire (utilisateur)

```powershell
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
Start-Sleep -Seconds 45
docker compose ps
```

Puis vérifier : http://localhost:8080 (2 workers ALIVE), http://localhost:9001 (`minioadmin`/`minioadmin`).

## Étape 3 — Vault Obsidian complété (23/11) — fait

- `docs/PLAN-Jalon.md` (ce fichier), `docs/Git.md` — créés.
- `docs/01 - Journal.md` — entrée datée 2026-11-23 ajoutée.
- `docs/06 - Captures à faire.md` — états réels renseignés.
- `docs/Pedali - Accueil.md` — liens vers les nouvelles notes.
- `README.md` — chiffres de stages corrigés, cases de captures cochées.
- `.gitignore` — rendus de vérification `docs/rapport/_p*.png` exclus.

## Étape 4 — Captures manquantes — à confirmer (utilisateur)

Présentes dans `captures/` : `Master UI.jpg`, `MinIO.jpg`, `Spark UI (DAG + stages).jpg`,
`job dag visualisation.jpg`, `stages.jpg` (+ `docs/captures/part2_*.png`).

Manquantes (non inventées) :
1. `explain(True)` en **capture écran** (seul un extrait texte existe : `docs/rapport/explain_extrait.txt`).
2. Sortie `mc ls --recursive local/lake` (Bronze + Silver) en capture.
3. Kafka : topic `trips` 3 partitions (`docker compose logs kafka-init`).
4. DAG/stages de la **Partie 3** (les captures ont l'air d'être Partie 2 — à confirmer).

Commandes de reproduction une fois le cluster relancé :

```powershell
docker compose exec -T -e TRIPS_INPUT=/opt/pedali/data/trips_history.jsonl spark-master `
  spark-submit --master spark://spark-master:7077 /opt/pedali/src/part2_rdd.py
docker compose exec -T -e PEDALI_PAUSE=120 -e SILVER_OUT=s3a://lake/silver/trips_history `
  -e TRIPS_INPUT=/opt/pedali/data/trips_history.jsonl spark-master `
  spark-submit --master spark://spark-master:7077 `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  /opt/pedali/src/part3_sql.py
```

## Étape 5 — Commit Git — à faire (utilisateur demande → j'exécute)

```powershell
git add .gitignore README.md REPORT.md docs/
git status -uall
git commit -m "feat(jalon1): rapport DOCX/PDF, plan et journal du vault, corrections README"
```

Push (géré par l'utilisateur) :

```powershell
git push origin main
```

Optionnel — basculer `origin` en SSH comme prévu au départ :

```powershell
git remote set-url origin git@github.com:benhajar005-blip/Projet-cosyst-me-Big-Data-2.git
```

## Étape 6 — Rapport final — fait (vérifié, pas de rebuild nécessaire)

- `build_rapport.py` déjà aligné sur les chiffres corrigés (`REPORT.md` modifié à 21h54,
  script + DOCX + PDF générés à 21h57) → aucun changement de contenu aujourd'hui.
- Vérifié PyMuPDF : **7 pages**, logo EMSI image sur la page 1, texte « 18 stages / 14 ex » présent.
- Rendus PNG : `docs/rapport/_p1.png` … `_p7.png` (non versionnés).

Commande de régénération (si contenu changé un jour) :

```powershell
python docs\rapport\build_rapport.py
# puis export PDF via Word COM (voir Journal 22/11)
```

## Critères de fin Jalon 1

- [x] Scripts P1–P3 exécutés sur cluster, résultats mesurés (22/11).
- [x] README + REPORT.md + vault complétés.
- [x] Rapport DOCX + PDF (7 pages, page de garde EMSI).
- [ ] Toutes les captures §4.1 cochées (voir Étape 4).
- [ ] Commit + push (Étape 5).
