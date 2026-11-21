"""ShopInsight Analytics — version Flask « Lite » (sans pandas ni numpy), prête pour Vercel.

Lancement :  python app.py   puis ouvrir http://127.0.0.1:5000
"""

import json

from flask import Flask, render_template, request

from src import data_loader as dl
from src import visualizations as viz

# Les fichiers statiques (CSS, plotly.js) sont dans « public/ » : c'est le dossier
# que Vercel sert directement. En local, Flask le sert aussi à la racine du site.
app = Flask(__name__, static_folder="public", static_url_path="")

# Le CSV est chargé une seule fois (si le chargement échoue, on réessaie à la requête suivante)
_cache = {"ds": None}


def donnees():
    """Retourne (dataset, message_erreur)."""
    if _cache["ds"] is None:
        try:
            _cache["ds"] = dl.charger_donnees()
        except (FileNotFoundError, ValueError) as erreur:
            return None, str(erreur)
    return _cache["ds"], None


# ------------------------------------------------------------ Formats français
def nombre(x, decimales=0):
    if x is None:
        return "—"
    return f"{x:,.{decimales}f}".replace(",", "\u202f").replace(".", ",")


def pourcent(x):
    return "—" if x is None else nombre(x, 1) + " %"


def affiche(v):
    """Valeur d'une cellule pour l'aperçu."""
    if v is None:
        return "—"
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else f"{v:.2f}"
    return v


def fig_json(fig):
    """Figure -> texte JSON (le « < » est échappé par sécurité)."""
    return json.dumps(fig, ensure_ascii=False).replace("<", "\\u003c")


def kpi(icone, titre, valeur, couleur):
    return {"icone": icone, "titre": titre, "valeur": valeur, "couleur": couleur}


@app.context_processor
def variables_communes():
    ds, _ = donnees()
    return {"nb_clients_total": None if ds is None else len(ds)}


def page_erreur(message):
    return render_template("erreur.html", message=message, page="erreur")


# ------------------------------------------------------------------ Page 1
@app.route("/")
def dashboard():
    ds, erreur = donnees()
    if erreur:
        return page_erreur(erreur)
    k = dl.calculer_kpis(ds)
    kpis = [
        kpi("👥", "Clients", nombre(k["nb_clients"]), "#B39DDB"),
        kpi("⚠️", "Taux de churn", pourcent(k["taux_churn"]), "#F48FB1"),
        kpi("💰", "Montant total des achats", nombre(k["montant_total"]), "#90CAF9"),
        kpi("🛒", "Prochaine commande (moy.)", nombre(k["prochaine_commande_moy"]), "#B39DDB"),
        kpi("⭐", "Satisfaction moyenne", nombre(k["satisfaction_moy"], 2), "#F8BBD0"),
    ]
    L = ds.lignes
    graphiques = [
        ("Clients par catégorie", fig_json(viz.donut(L, "categorie_client"))),
        ("Répartition du churn", fig_json(viz.donut_churn(L))),
        ("Clients par ville (top 10)", fig_json(viz.barres(L, "ville"))),
        ("Montant des prochaines commandes",
         fig_json(viz.histogramme(L, "montant_prochaine_commande", "Montant"))),
    ]
    return render_template("dashboard.html", page="dashboard", kpis=kpis, graphiques=graphiques)


# ------------------------------------------------------------------ Page 2
@app.route("/clients")
def clients():
    ds, erreur = donnees()
    if erreur:
        return page_erreur(erreur)

    villes = sorted(set(ds.valeurs("ville")))
    categories = sorted(set(ds.valeurs("categorie_client")))
    if request.args.get("f"):  # formulaire envoyé : on lit les cases cochées
        choix_villes = request.args.getlist("ville")
        choix_cats = request.args.getlist("categorie")
    else:  # première visite : tout est coché
        choix_villes, choix_cats = villes, categories

    filtre = [l for l in ds.lignes
              if l["ville"] in choix_villes and l["categorie_client"] in choix_cats]
    graphiques = []
    if filtre:
        graphiques = [
            ("Répartition par ville (top 10)", fig_json(viz.barres(filtre, "ville"))),
            ("Répartition par catégorie de client", fig_json(viz.donut(filtre, "categorie_client"))),
            ("Canaux d'acquisition", fig_json(viz.barres(filtre, "canal_acquisition"))),
            ("Catégories de produits préférées",
             fig_json(viz.barres(filtre, "categorie_produit_preferee"))),
        ]
    return render_template(
        "clients.html", page="clients", villes=villes, categories=categories,
        choix_villes=choix_villes, choix_cats=choix_cats,
        nb_filtre=len(filtre), graphiques=graphiques,
    )


# ------------------------------------------------------------------ Page 3
@app.route("/churn")
def churn():
    ds, erreur = donnees()
    if erreur:
        return page_erreur(erreur)
    d = [l for l in ds.lignes if l["churn"] is not None]
    if not d:
        return page_erreur("La colonne « churn » ne contient aucune valeur exploitable.")

    nb_risque = sum(l["churn"] for l in d)
    kpis = [
        kpi("⚠️", "Clients à risque (churn)", pourcent(nb_risque / len(d) * 100), "#F48FB1"),
        kpi("😟", "Nombre de clients à risque", nombre(nb_risque), "#B39DDB"),
        kpi("😊", "Clients actifs", nombre(len(d) - nb_risque), "#90CAF9"),
    ]
    graphiques = [
        ("Churn / non-churn", fig_json(viz.donut_churn(d))),
        ("Churn par catégorie de client",
         fig_json(viz.taux_churn_par_groupe(d, "categorie_client", titre_x="Catégorie de client"))),
        ("Churn selon la satisfaction",
         fig_json(viz.taux_churn_par_groupe(d, "note_satisfaction", True, "Note de satisfaction"))),
        ("Churn selon les jours depuis la dernière commande",
         fig_json(viz.taux_churn_par_groupe(d, "derniere_commande_jours", True,
                                            "Jours depuis la dernière commande"))),
    ]
    return render_template("churn.html", page="churn", kpis=kpis, graphiques=graphiques)


# ------------------------------------------------------------------ Page 4
@app.route("/exploration")
def exploration():
    ds, erreur = donnees()
    if erreur:
        return page_erreur(erreur)

    q = dl.resume_qualite(ds)
    kpis = [
        kpi("📄", "Lignes", nombre(q["nb_lignes"]), "#B39DDB"),
        kpi("🧱", "Colonnes", nombre(q["nb_colonnes"]), "#90CAF9"),
        kpi("❓", "Valeurs manquantes", nombre(q["nb_manquantes"]), "#F48FB1"),
        kpi("📑", "Doublons", nombre(q["nb_doublons"]), "#F8BBD0"),
    ]
    manquantes = q["manquantes_par_colonne"][:10]

    if request.args.get("f"):
        colonnes = [c for c in request.args.getlist("col") if c in ds.colonnes]
    else:
        colonnes = ds.colonnes[:8]
    apercu = [[affiche(l[c]) for c in colonnes] for l in ds.lignes[:5]]  # 5 lignes seulement

    stats = [(nom, *[nombre(v, 2) for v in valeurs])
             for nom, *valeurs in dl.stats_descriptives(ds)]

    return render_template(
        "exploration.html", page="exploration", kpis=kpis, manquantes=manquantes,
        toutes=ds.colonnes, colonnes=colonnes, apercu_cols=colonnes,
        apercu=apercu, stats=stats,
    )


# ------------------------------------------------------------------ Page 5
@app.route("/apropos")
def apropos():
    ds, _ = donnees()
    return render_template("apropos.html", page="apropos",
                           nb_lignes=None if ds is None else len(ds),
                           nb_colonnes=None if ds is None else len(ds.colonnes))


if __name__ == "__main__":
    app.run(debug=True)
