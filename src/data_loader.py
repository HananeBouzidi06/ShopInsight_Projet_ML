"""Chargement du CSV et calcul des indicateurs, en Python pur (module csv).

Aucune bibliothèque compilée (pas de pandas/numpy) : le code fonctionne même
sur les PC Windows où une politique de sécurité bloque ces fichiers.
"""

import csv
import statistics
from collections import Counter
from pathlib import Path

# Chemin relatif au projet
RACINE = Path(__file__).resolve().parent.parent
CHEMIN_CSV = RACINE / "data" / "ecommerce_clients.csv"

COLONNES_TEXTE = [
    "genre", "tranche_age", "ville", "categorie_client",
    "canal_acquisition", "categorie_produit_preferee",
]
COLONNES_NOMBRES = [
    "nb_commandes_total", "nb_visites_30j", "duree_moy_visite_min",
    "taux_rebond", "nb_produits_wishlist", "derniere_commande_jours",
    "montant_total_achats", "note_satisfaction", "montant_prochaine_commande",
]
COLONNES_ATTENDUES = COLONNES_TEXTE + COLONNES_NOMBRES + ["churn"]

VIDES = {"", "nan", "na", "n/a", "null", "none"}  # écritures possibles d'une valeur manquante
OUI = {"1", "1.0", "true", "oui", "yes", "vrai"}
NON = {"0", "0.0", "false", "non", "no", "faux"}


class Donnees:
    """Le dataset : liste de colonnes + liste de lignes (dictionnaires)."""

    def __init__(self, colonnes, lignes, nb_doublons):
        self.colonnes = colonnes
        self.lignes = lignes
        self.nb_doublons = nb_doublons

    def __len__(self):
        return len(self.lignes)

    def valeurs(self, colonne):
        """Valeurs non manquantes d'une colonne."""
        return [l[colonne] for l in self.lignes if l[colonne] is not None]


def _texte(v):
    v = (v or "").strip()
    return None if v.lower() in VIDES else v


def _nombre(v):
    t = _texte(v)
    if t is None:
        return None
    try:
        return float(t.replace(",", ".").replace("\u202f", "").replace(" ", ""))
    except ValueError:
        return None  # nombre illisible -> traité comme manquant


def _churn(v):
    t = (_texte(v) or "").lower()
    return 1 if t in OUI else 0 if t in NON else None


def _lire_lignes_brutes(chemin: Path):
    """Lit le fichier (encodage utf-8 puis latin-1) et devine le séparateur , ou ;"""
    for encodage in ("utf-8-sig", "latin-1"):
        try:
            with open(chemin, newline="", encoding=encodage) as f:
                contenu = f.read()
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("Impossible de lire l'encodage du fichier CSV.")
    premiere = contenu.splitlines()[0] if contenu.strip() else ""
    separateur = ";" if premiere.count(";") > premiere.count(",") else ","
    return list(csv.reader(contenu.splitlines(), delimiter=separateur))


def charger_donnees(chemin: Path = CHEMIN_CSV) -> Donnees:
    """Charge le CSV complet. Lève une erreur claire en français si besoin."""
    if not chemin.exists():
        raise FileNotFoundError(
            f"Le fichier de données est introuvable : {chemin.name}. "
            "Place-le dans le dossier « data » du projet : data/ecommerce_clients.csv"
        )
    brut = [l for l in _lire_lignes_brutes(chemin) if any(c.strip() for c in l)]
    if len(brut) < 2:
        raise ValueError("Le fichier CSV est vide.")

    colonnes = [c.strip() for c in brut[0]]
    manquantes = [c for c in COLONNES_ATTENDUES if c not in colonnes]
    if manquantes:
        raise ValueError("Colonnes absentes du CSV : " + ", ".join(manquantes))

    lignes, vues = [], Counter()
    for ligne in brut[1:]:
        ligne = (ligne + [""] * len(colonnes))[: len(colonnes)]  # complète les lignes trop courtes
        vues[tuple(c.strip() for c in ligne)] += 1
        brute = dict(zip(colonnes, ligne))
        propre = {}
        for col in colonnes:
            if col in COLONNES_NOMBRES:
                propre[col] = _nombre(brute[col])
            elif col == "churn":
                propre[col] = _churn(brute[col])
            else:
                propre[col] = _texte(brute[col])
        lignes.append(propre)

    nb_doublons = sum(n - 1 for n in vues.values())
    return Donnees(colonnes, lignes, nb_doublons)


def moyenne(valeurs):
    """Moyenne en ignorant les valeurs manquantes (None si rien à calculer)."""
    v = [x for x in valeurs if x is not None]
    return sum(v) / len(v) if v else None


def calculer_kpis(ds: Donnees) -> dict:
    churn = moyenne(ds.valeurs("churn"))
    return {
        "nb_clients": len(ds),
        "taux_churn": None if churn is None else churn * 100,
        "montant_total": sum(ds.valeurs("montant_total_achats")),
        "prochaine_commande_moy": moyenne(ds.valeurs("montant_prochaine_commande")),
        "satisfaction_moy": moyenne(ds.valeurs("note_satisfaction")),
    }


def resume_qualite(ds: Donnees) -> dict:
    manquantes = {c: sum(1 for l in ds.lignes if l[c] is None) for c in ds.colonnes}
    manquantes = {c: n for c, n in manquantes.items() if n > 0}
    triees = sorted(manquantes.items(), key=lambda x: -x[1])
    return {
        "nb_lignes": len(ds),
        "nb_colonnes": len(ds.colonnes),
        "nb_manquantes": sum(manquantes.values()),
        "nb_doublons": ds.nb_doublons,
        "manquantes_par_colonne": triees,
    }


def stats_descriptives(ds: Donnees):
    """Pour chaque colonne numérique : moyenne, écart-type, min, médiane, max."""
    resultat = []
    for col in COLONNES_NOMBRES:
        v = ds.valeurs(col)
        if not v:
            continue
        ecart = statistics.stdev(v) if len(v) > 1 else 0.0
        resultat.append((col, statistics.fmean(v), ecart, min(v), statistics.median(v), max(v)))
    return resultat
