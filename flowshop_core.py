# -*- coding: utf-8 -*-
"""
flowshop_core.py - Noyau de calcul de l'atelier de tapioca (flow shop à 9 machines)

Tiré de ProjetRO.py (JupyterLab). Les fonctions ne lisent plus de variables globales :
elles reçoivent leurs données en paramètres, pour pouvoir être appelées par l'interface.
Toutes les durées sont en HEURES (réglages en heures, débits en kg/h ou unités/h).
"""
import math
import itertools
import numpy as np

# ------------------------------------------------------------------ DONNÉES PAR DÉFAUT
MACHINES = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9"]
M = len(MACHINES)

# Le tapioca blanc (A) ne passe pas par la coloration (M6)
GAMMES = {
    "A": [1, 2, 3, 4, 5, 7, 8, 9],
    "B": [1, 2, 3, 4, 5, 6, 7, 8, 9],
}

REGLAGE_DEF = {1: 0.083, 2: 0.666, 3: 0.130, 4: 0.16, 5: 0.25,
               6: 0.20, 7: 0.25, 8: 0.16, 9: 0.083}          # heures
DEBIT_DEF = {1: 400, 2: 240, 3: 400, 4: 160, 5: 85, 6: 140, 7: 45}  # kg/h (M8 et M9 : voir FORMATS)
RENDEMENT_DEF = 0.21

FORMATS_DEF = {
    "500g": {"poids_kg": 0.5, "debit_emb": 20, "debit_etiq": 25},
    "1kg":  {"poids_kg": 1.0, "debit_emb": 18, "debit_etiq": 23},
    "3kg":  {"poids_kg": 3.0, "debit_emb": 10, "debit_etiq": 15},
}

# (nom, gamme, Q en kg, format)
LOTS_DEF = [
    ("L1", "A", 100, "500g"),
    ("L2", "A", 100, "1kg"),
    ("L3", "A", 100, "3kg"),
    ("L4", "B", 100, "500g"),
    ("L5", "B", 100, "1kg"),
    ("L6", "B", 100, "3kg"),
]


# ------------------------------------------------------------------ DURÉES
def nb_unites(Q, fmt, formats):
    return math.ceil(Q / formats[fmt]["poids_kg"])


def duree(lot, machine, reglage, debit, formats, rendement):
    """Durée (h) du lot sur la machine (1 à 9). 0 si la machine n'est pas dans la gamme."""
    nom, gamme, Q, fmt = lot
    if machine not in GAMMES[gamme]:
        return 0.0
    if machine == 8:                                   # emballage
        return reglage[8] + nb_unites(Q, fmt, formats) / formats[fmt]["debit_emb"]
    if machine == 9:                                   # étiquetage
        return reglage[9] + nb_unites(Q, fmt, formats) / formats[fmt]["debit_etiq"]
    if machine == 7:                                   # séchage : sur Q
        return reglage[7] + Q / debit[7]
    R = Q / rendement                                  # machines 1 à 6 : sur R
    return reglage[machine] + R / debit[machine]


def matrice_durees(lots, reglage, debit, formats, rendement):
    return np.array([[duree(lot, m, reglage, debit, formats, rendement)
                      for m in range(1, M + 1)] for lot in lots])


# ------------------------------------------------------------------ MAKESPAN
def makespan(seq, P, detail=False):
    n, m = len(seq), P.shape[1]
    debut = np.zeros((n, m))
    fin = np.zeros((n, m))
    for i, j in enumerate(seq):
        for k in range(m):
            machine_libre = fin[i - 1][k] if i > 0 else 0.0
            lot_pret = fin[i][k - 1] if k > 0 else 0.0
            # CORRECTION : ces deux lignes doivent être DANS la boucle sur k
            debut[i][k] = max(machine_libre, lot_pret)
            fin[i][k] = debut[i][k] + P[j][k]
    if detail:
        return fin[-1][-1], debut, fin
    return fin[-1][-1]


def _cmax_rapide(seq, Pl):
    """Même calcul que makespan, sur une liste de listes (beaucoup plus rapide)."""
    C = [0.0] * len(Pl[0])
    for j in seq:
        ligne = Pl[j]
        C[0] += ligne[0]
        for k in range(1, len(C)):
            C[k] = (C[k] if C[k] > C[k - 1] else C[k - 1]) + ligne[k]
    return C[-1]


# ------------------------------------------------------------------ MÉTHODES
def johnson2machines(a, b):
    lots = range(len(a))
    gauche = sorted([j for j in lots if a[j] <= b[j]], key=lambda j: a[j])
    droite = sorted([j for j in lots if a[j] > b[j]], key=lambda j: -b[j])
    return gauche + droite


def CDS(P):
    P = np.asarray(P, dtype=float)
    n, m = P.shape
    candidats = []
    for k in range(1, m):
        a = P[:, :k].sum(axis=1)
        b = P[:, m - k:].sum(axis=1)
        seq = johnson2machines(a, b)
        candidats.append((k, seq, makespan(seq, P)))
    meilleur = min(candidats, key=lambda c: c[2])
    return meilleur, candidats


def palmer(P):
    n, m = P.shape
    coeffs = np.array([2 * k - m - 1 for k in range(1, m + 1)])
    indices = P @ coeffs
    seq = sorted(range(n), key=lambda j: -indices[j])
    return seq, coeffs, indices


def neh(P):
    ordre = sorted(range(P.shape[0]), key=lambda j: -P[j].sum())
    Pl = P.tolist()
    seq = []
    for j in ordre:
        best_seq, best_c = None, float("inf")
        for pos in range(len(seq) + 1):
            test = seq[:pos] + [j] + seq[pos:]
            c = _cmax_rapide(test, Pl)
            if c < best_c:
                best_seq, best_c = test, c
        seq = best_seq
    return seq


def optimum_exact(P):
    n = P.shape[0]
    Pl = P.tolist()
    resultats = []
    for s in itertools.permutations(range(n)):
        resultats.append((list(s), _cmax_rapide(s, Pl)))
    meilleur = min(resultats, key=lambda t: t[1])
    return meilleur, resultats


# ------------------------------------------------------------------ AJOUTS POUR L'APPLICATION WEB
def neh_detail(P, noms):
    """NEH avec trace pas à pas. Retourne (séquence, Cmax, texte de la trace)."""
    Pl = P.tolist()
    T = P.sum(axis=1)
    ordre = sorted(range(P.shape[0]), key=lambda j: -T[j])
    log = ["Totaux T(j) : " + ", ".join(f"{noms[j]} = {T[j]:.2f}" for j in range(len(noms))),
           "Ordre d'insertion : " + ", ".join(noms[j] for j in ordre), ""]
    seq, cmax = [], 0.0
    for j in ordre:
        best_seq, best_c = None, float("inf")
        for pos in range(len(seq) + 1):
            test = seq[:pos] + [j] + seq[pos:]
            c = _cmax_rapide(test, Pl)
            log.append(f"  {noms[j]} en position {pos + 1} : {'-'.join(noms[x] for x in test)} -> Cmax = {c:.2f} h")
            if c < best_c:
                best_seq, best_c = test, c
        seq, cmax = best_seq, best_c
        log += [f"==> on garde {'-'.join(noms[x] for x in seq)} (Cmax = {cmax:.2f} h)", ""]
    return seq, cmax, "\n".join(log)


def valider_saisies(rendement, df_postes, df_formats, df_lots):
    """Convertit les tableaux saisis en dictionnaires/listes ; lève ValueError si une valeur est invalide."""
    def nombre(v, nom, strict=True):
        try:
            x = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"{nom} : valeur manquante ou non numérique.")
        if x != x or (x <= 0 if strict else x < 0):
            raise ValueError(f"{nom} : valeur {'strictement positive' if strict else 'positive ou nulle'} requise.")
        return x

    rendement = nombre(rendement, "Rendement")
    if rendement > 1:
        raise ValueError("Rendement : doit être compris entre 0 et 1.")
    reglage = {m: nombre(df_postes.iloc[m - 1]["Réglage (h)"], f"Réglage de M{m}", strict=False) for m in range(1, 10)}
    debit = {m: nombre(df_postes.iloc[m - 1]["Débit (kg/h)"], f"Débit de M{m}") for m in range(1, 8)}
    formats = {}
    for fmt, r in df_formats.iterrows():
        formats[fmt] = {"poids_kg": nombre(r["Poids (kg)"], f"Poids du format {fmt}"),
                        "debit_emb": nombre(r["Débit emballage (u/h)"], f"Débit d'emballage {fmt}"),
                        "debit_etiq": nombre(r["Débit étiquetage (u/h)"], f"Débit d'étiquetage {fmt}")}
    lots = []
    for i, (_, r) in enumerate(df_lots.iterrows(), start=1):
        if r["Gamme"] not in GAMMES or r["Format"] not in formats:
            raise ValueError(f"Lot L{i} : gamme ou format manquant.")
        lots.append((f"L{i}", r["Gamme"], nombre(r["Q (kg)"], f"Quantité du lot L{i}"), r["Format"]))
    if len(lots) < 2:
        raise ValueError("Il faut au moins 2 lots.")
    return rendement, reglage, debit, formats, lots


def resoudre(lots, reglage, debit, formats, rendement, n_max_exact=8):
    """Calcule la matrice des durées et les séquences de toutes les méthodes."""
    P = matrice_durees(lots, reglage, debit, formats, rendement)
    n = len(lots)
    noms = [l[0] for l in lots]
    seqs = {"Ordre initial": list(range(n)),
            "Palmer": palmer(P)[0],
            "CDS": CDS(P)[0][1]}
    seq_neh, _, log = neh_detail(P, noms)
    seqs["NEH"] = seq_neh
    exact = n <= n_max_exact
    if exact:
        seqs["Optimum exact"] = optimum_exact(P)[0][0]
    cmax = {k: float(makespan(s, P)) for k, s in seqs.items()}
    return {"P": P, "seqs": seqs, "cmax": cmax, "exact": exact, "log_neh": log}


def gantt_figure(seq, P, noms_lots, noms_machines, titre="Diagramme de Gantt"):
    """Figure matplotlib du diagramme de Gantt (sans pyplot, adaptée à Streamlit)."""
    import numpy as _np
    from matplotlib import cm
    from matplotlib.figure import Figure
    cmax, debut, fin = makespan(seq, P, detail=True)
    m = P.shape[1]
    couleurs = cm.tab10(_np.linspace(0, 1, 10))
    fig = Figure(figsize=(12, 0.6 * m + 2))
    ax = fig.subplots()
    for i, j in enumerate(seq):
        for k in range(m):
            d = P[j][k]
            if d > 0:
                ax.barh(k, d, left=debut[i][k], color=couleurs[j % 10], edgecolor="black")
                ax.text(debut[i][k] + d / 2, k, noms_lots[j], ha="center", va="center", fontsize=8)
    ax.set_yticks(range(m))
    ax.set_yticklabels(noms_machines)
    ax.invert_yaxis()
    ax.axvline(cmax, color="red", linestyle="--")
    ax.set_xlabel("Temps (h)")
    ax.set_title(f"{titre}\nMakespan = {cmax:.2f} h")
    fig.tight_layout()
    return fig
