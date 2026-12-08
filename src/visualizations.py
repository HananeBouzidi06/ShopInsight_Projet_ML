"""Graphiques Plotly. Chaque fonction renvoie un dictionnaire {data, layout}
que plotly.js (dans le navigateur) dessine : aucune bibliothèque Python nécessaire."""

from bisect import bisect_left
from collections import Counter

# Palette du projet
ROSE = "#F8BBD0"
ROSE_CLAIR = "#FCE4EC"
VIOLET = "#B39DDB"
BLEU = "#90CAF9"
TEXTE = "#263238"
ROSE_FONCE = "#F48FB1"  # rose plus soutenu pour garder les barres lisibles
SEQUENCE = [VIOLET, BLEU, ROSE_FONCE, ROSE, "#9FA8DA", "#80CBC4", "#CE93D8", "#B0BEC5"]

NOM_CHURN = {0: "Client actif", 1: "Client à risque (churn)"}


def _mise_en_page(**extra) -> dict:
    """Style commun : fond transparent, police sombre, grille rose très clair."""
    axe = {"gridcolor": ROSE_CLAIR, "zeroline": False, "automargin": True}
    layout = {
        "height": 340,
        "margin": {"l": 10, "r": 10, "t": 10, "b": 10},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"color": TEXTE, "family": "Segoe UI, Inter, sans-serif"},
        "transition": {"duration": 550, "easing": "cubic-in-out"},
        "xaxis": dict(axe), "yaxis": dict(axe),
    }
    for cle, valeur in extra.items():
        if isinstance(valeur, dict) and isinstance(layout.get(cle), dict):
            layout[cle].update(valeur)
        else:
            layout[cle] = valeur
    return layout


def _anneau(labels, valeurs, couleurs, texte) -> dict:
    trace = {"type": "pie", "labels": labels, "values": valeurs, "hole": 0.55,
             "textinfo": texte, "sort": False,
             "marker": {"colors": couleurs, "line": {"color": "white", "width": 2}}}
    return {"data": [trace], "layout": _mise_en_page()}


def donut(lignes, colonne) -> dict:
    """Anneau : répartition d'une colonne."""
    comptes = Counter(l[colonne] for l in lignes if l[colonne] is not None).most_common()
    return _anneau([c[0] for c in comptes], [c[1] for c in comptes], SEQUENCE, "percent")


def donut_churn(lignes) -> dict:
    """Anneau churn / non-churn avec libellés clairs."""
    comptes = Counter(l["churn"] for l in lignes if l["churn"] is not None)
    cles = [k for k in (0, 1) if comptes[k]]
    couleurs = [BLEU if k == 0 else ROSE_FONCE for k in cles]
    return _anneau([NOM_CHURN[k] for k in cles], [comptes[k] for k in cles],
                   couleurs, "percent+value")


def barres(lignes, colonne, top=10) -> dict:
    """Barres horizontales : nombre de clients par modalité (top 10)."""
    comptes = Counter(l[colonne] for l in lignes if l[colonne] is not None).most_common(top)
    comptes.reverse()  # la plus grande barre en haut
    trace = {"type": "bar", "orientation": "h",
             "x": [c[1] for c in comptes], "y": [str(c[0]) for c in comptes],
             "marker": {"color": VIOLET, "cornerradius": 8},
             "hovertemplate": "%{y}<br>Clients : %{x}<extra></extra>"}
    layout = _mise_en_page(xaxis={"title": {"text": "Nombre de clients"}},
                           yaxis={"type": "category"})
    return {"data": [trace], "layout": layout}


def histogramme(lignes, colonne, titre_x) -> dict:
    """Histogramme d'une colonne numérique (plotly.js calcule les classes)."""
    valeurs = [l[colonne] for l in lignes if l[colonne] is not None]
    trace = {"type": "histogram", "x": valeurs, "nbinsx": 25,
             "marker": {"color": BLEU, "line": {"color": "white", "width": 1}}}
    layout = _mise_en_page(xaxis={"title": {"text": titre_x}},
                           yaxis={"title": {"text": "Nombre de clients"}}, bargap=0.05)
    return {"data": [trace], "layout": layout}


def _fmt(x, entiers) -> str:
    return f"{x:.0f}" if entiers else f"{x:.1f}"


def _quantile(tri, q):
    """Quantile avec interpolation linéaire (liste déjà triée)."""
    pos = (len(tri) - 1) * q
    i, reste = int(pos), pos - int(pos)
    return tri[i] if i + 1 >= len(tri) else tri[i] + (tri[i + 1] - tri[i]) * reste


def _tranches(valeurs, nb_tranches=5):
    """Associe chaque valeur à une tranche lisible (ex. « 12 – 30 »).

    Retourne (étiquette de chaque valeur, liste ordonnée des étiquettes).
    Si la colonne a peu de valeurs différentes, on garde les valeurs telles quelles.
    """
    entiers = all(float(v).is_integer() for v in valeurs)
    distinctes = sorted(set(valeurs))
    if len(distinctes) <= 6:
        noms = {v: _fmt(v, entiers) for v in distinctes}
        return [noms[v] for v in valeurs], [noms[v] for v in distinctes]

    tri = sorted(valeurs)
    bornes = sorted({_quantile(tri, i / nb_tranches) for i in range(nb_tranches + 1)})
    noms = [f"{_fmt(bornes[k], entiers)} – {_fmt(bornes[k + 1], entiers)}"
            for k in range(len(bornes) - 1)]
    etiquettes = []
    for v in valeurs:
        k = min(max(bisect_left(bornes, v) - 1, 0), len(noms) - 1)  # tranche (a ; b]
        etiquettes.append(noms[k])
    return etiquettes, noms


def taux_churn_par_groupe(lignes, colonne, numerique=False, titre_x="") -> dict:
    """Barres : taux de churn (%) pour chaque groupe d'une colonne."""
    utiles = [l for l in lignes if l["churn"] is not None and l[colonne] is not None]
    if numerique:
        groupes, ordre = _tranches([l[colonne] for l in utiles])
    else:
        groupes = [l[colonne] for l in utiles]
        ordre = sorted(set(groupes))

    total, risque = Counter(groupes), Counter()
    for g, l in zip(groupes, utiles):
        risque[g] += l["churn"]
    ordre = [g for g in ordre if total[g]]
    taux = [risque[g] / total[g] * 100 for g in ordre]

    trace = {"type": "bar", "x": ordre, "y": taux, "customdata": [total[g] for g in ordre],
             "marker": {"color": ROSE_FONCE, "cornerradius": 8},
             "texttemplate": "%{y:.0f} %", "textposition": "outside",
             "hovertemplate": "%{x}<br>Churn : %{y:.1f} %<br>Clients : %{customdata}<extra></extra>"}
    haut = max(max(taux, default=0) * 1.25, 10)
    layout = _mise_en_page(xaxis={"title": {"text": titre_x}, "type": "category"},
                           yaxis={"title": {"text": "Taux de churn (%)"}, "range": [0, haut]})
    return {"data": [trace], "layout": layout}
