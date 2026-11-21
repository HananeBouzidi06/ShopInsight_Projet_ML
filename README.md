# 🛍️ ShopInsight Analytics (version Flask « Lite »)

Application de Business Intelligence pour analyser le comportement des clients d'une plateforme e-commerce.
Projet **Intelligence Artificielle — Option Big Data**. Technologies : Python · Flask · Plotly.js.

## Pourquoi « Lite » ?
Cette version n'utilise ni pandas ni numpy (bibliothèques compilées que certains PC Windows bloquent avec
« An Application Control policy has blocked this file »). Les calculs sont faits en Python pur
(module `csv`), les graphiques sont dessinés par Plotly.js, fourni dans `static/` (aucun Internet requis).

## Lancement (Windows + VS Code)
1. Mets ton fichier dans **`data/ecommerce_clients.csv`**.
2. Ouvre un terminal dans le dossier du projet, puis :
```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
3. Ouvre http://127.0.0.1:5000 dans ton navigateur (Ctrl + C dans le terminal pour arrêter).

## Pages
Dashboard · Analyse des clients (filtres ville + catégorie) · Analyse du churn · Exploration des données · À propos

## Structure
```
app.py                 # serveur Flask et routes
templates/             # pages HTML
public/                # style.css + plotly.min.js (dossier servi par Vercel)
src/data_loader.py     # lecture du CSV, KPI, statistiques
src/visualizations.py  # graphiques Plotly
data/ecommerce_clients.csv
```
Le CSV complet sert aux calculs ; l'interface affiche au maximum 5 lignes (aperçu) ou 10 lignes (tableaux).
Aucune prédiction : uniquement les données observées.

## Mise en ligne sur Vercel
1. Crée un dépôt GitHub et envoie-y tous les fichiers (sans le dossier `.venv`), y compris `data/ecommerce_clients.csv`.
2. Sur vercel.com : **Add New > Project**, choisis le dépôt, puis **Deploy** (aucun réglage nécessaire).
3. Vercel donne un lien du type `https://nom-du-projet.vercel.app` à partager.

⚠️ Le site est public : l'aperçu montre 5 lignes du CSV. Ne mets en ligne que des données que tu acceptes de montrer.
