---
tags: [pedali, git]
date: 2026-11-23
---
# Git — état du dépôt

> Plan : [[PLAN-Jalon]] · Journal : [[01 - Journal]] · Retour : [[Pedali - Accueil]]

Dépôt : `C:\Users\LENOVO\Desktop\2027_school\Ecosystem_Big_Data\pedali`

## État constaté le 23/11/2026

| Élément | Valeur |
|---|---|
| Branche | **`main`** (pas `master`) |
| Commits | **1** : `65bacaa` « feat: jalon 1 - cluster docker, parties 1-3, docs » |
| Remote | `origin` = `https://github.com/benhajar005-blip/Projet-cosyst-me-Big-Data-2.git` |
| Suivi | `main` → `origin/main`, à jour (déjà poussé une fois) |
| Working tree | `REPORT.md` modifié · `docs/rapport/` non suivi (docx, pdf, build_rapport.py, images) |
| `.gitignore` | `data/`, `*.jsonl`, `.venv/`, `__pycache__/`, workspace Obsidian, `docs/rapport/_p*.png` (ajouté le 23/11) |

> ⚠️ Le contexte annoncé « branche master / 0 commit / aucun remote » ne correspond plus :
> le dépôt a été initialisé, commité et poussé depuis.

## Commandes (les exécute l'utilisateur ; jamais de push automatique)

```powershell
git status -uall
git add .gitignore README.md REPORT.md docs/
git commit -m "feat(jalon1): rapport DOCX/PDF, plan et journal du vault, corrections README"
git push origin main
```

Remote SSH attendu (si passage en SSH voulu) :

```powershell
git remote set-url origin git@github.com:benhajar005-blip/Projet-cosyst-me-Big-Data-2.git
git remote -v
```

## Non versionné (volontairement)

- `data/` (50 000 événements générés, 2,1 Mo)
- `docs/rapport/_p1.png` … `_p7.png` (rendus de vérification PyMuPDF)
- `docs/.obsidian/workspace*`, `docs/.trash/`
