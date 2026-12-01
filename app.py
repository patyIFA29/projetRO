# -*- coding: utf-8 -*-
"""
app.py - Application web (Streamlit) : ordonnancement de l'atelier de tapioca (flow shop à 9 machines)

Lancer en local :   streamlit run app.py
Les calculs viennent de flowshop_core.py 
"""
import pandas as pd
import streamlit as st

import flowshop_core as fc
TITRE = "Atelier de production de tapioca – Ordonnancement flow shop"
SOUS_TITRE = "9 machines · durées en heures · méthodes : Palmer, CDS, NEH, optimum exact"
BLEU = "#2F81F7"        # bleu des badges, lignes et boutons
TEXTE_CLAIR = "#B8C7E6"  # texte secondaire

st.set_page_config(page_title="Ordonnancement-Atelier de production", page_icon="🏭", layout="wide")
import base64

with open("img2.webp", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()

st.markdown(f"""
<style>

[data-testid="stAppViewContainer"] {{
    background-image: 
        linear-gradient(rgba(0,0,0,0.75), rgba(0,0,0,0.75)),
        url("data:image/jpeg;base64,{encoded_image}");

    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
    background-attachment: fixed;
}}

[data-testid="stHeader"] {{
    background: transparent;
}}

</style>
""", unsafe_allow_html=True)
st.title("🏭 Atelier de production de tapioca – Ordonnancement flow shop")
st.caption("9 machines · durées en heures · méthodes : Palmer, CDS, NEH, optimum exact")
def titre_section(num, texte, sous_titre=""):
    """Titre de section : badge bleu numéroté + titre + phrase d'explication."""
    st.markdown(
        "<div style='display:flex;align-items:center;gap:12px;margin:2px 0 4px 0'>"
        f"<div style='background:{BLEU};color:#FFFFFF;font-weight:800;font-size:1.3rem;min-width:40px;height:40px;"
        "display:flex;align-items:center;justify-content:center;border-radius:8px'>" + str(num) + "</div>"
        f"<div style='color:#FFFFFF;font-size:1.7rem;font-weight:800'>{texte}</div></div>"
        f"<div style='color:{TEXTE_CLAIR};margin:0 0 10px 52px'>{sous_titre}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ TITRE PRINCIPAL
st.markdown(
    f"<div style='display:flex;align-items:center;gap:16px;border-bottom:3px solid {BLEU};padding-bottom:10px;"
    "margin-bottom:8px'><div style='font-size:2.6rem'>🏭</div>"
    f"<div style='color:#FFFFFF;font-size:2.1rem;font-weight:800;letter-spacing:0.5px'>{TITRE}</div></div>"
    f"<div style='color:{TEXTE_CLAIR};font-size:1.05rem;margin-bottom:14px'>⚙️ {SOUS_TITRE}</div>",
    unsafe_allow_html=True)
NOMS = ["Épluchage" ,"lavage", "Râpage", "Pressage", "Cuisson-granulation",
         "Coloration", "Séchage", "Emballage", "Étiquetage"]

# ------------------------------------------------------------------ 1. POSTES ET FORMATS
with st.container(border=True):
    titre_section(1, "Postes et formats", "Réglages, débits des machines et caractéristiques des formats")
    rendement = st.number_input("Rendement (Q = rendement × R)", min_value=0.01, max_value=1.0,
                                value=float(fc.RENDEMENT_DEF), step=0.01, format="%.2f")
    col1, col2 = st.columns(2)
with col1:
    st.markdown("#### 📊 Réglages et débits des postes")
    df_postes = pd.DataFrame({
        "Machine": [f"M{m}" for m in range(1, 10)],
        "Nom": NOMS,
        "Réglage (h)": [float(fc.REGLAGE_DEF[m]) for m in range(1, 10)],
        "Débit (kg/h)": [float(fc.DEBIT_DEF[m]) if m in fc.DEBIT_DEF else None for m in range(1, 10)],
    })
    postes = st.data_editor(
        df_postes, hide_index=True, disabled=["Machine"], key="postes",
        column_config={
            "Réglage (h)": st.column_config.NumberColumn(min_value=0.0, format="%.3f"),
            "Débit (kg/h)": st.column_config.NumberColumn(min_value=0.0, format="%.1f",
                                                          help="M8 et M9 : voir les formats"),
        })
    st.caption("M1 à M6 : réglage + R / débit (R = Q / rendement). M7 (séchage) : réglage + Q / débit. "
               "M8 et M9 : réglage + nombre d'unités / débit du format (débit inutilisé pour M8 et M9 ici).")
with col2:
    st.markdown("#### 📦 Formats")
    df_formats = pd.DataFrame(
        {k: {"Poids (kg)": v["poids_kg"], "Débit emballage (u/h)": float(v["debit_emb"]),
             "Débit étiquetage (u/h)": float(v["debit_etiq"])} for k, v in fc.FORMATS_DEF.items()}).T
    df_formats.index.name = "Format"
    formats = st.data_editor(df_formats, key="formats", column_config={
        "Poids (kg)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Débit emballage (u/h)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
        "Débit étiquetage (u/h)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
    })
    st.info("Gamme A (blanc) : sans M6 (coloration). Gamme B (jaune) : toutes les machines.")

# ------------------------------------------------------------------ 2. LOTS
with st.container(border=True):
    titre_section(2, "Lots à produire", "Nombre de lots, puis gamme, quantité et format de chaque lot")
    nb = int(st.number_input("Nombre de lots", min_value=2, max_value=30, value=len(fc.LOTS_DEF), step=1))
    fmt_noms = list(fc.FORMATS_DEF)
    lignes = []
    for j in range(nb):
        if j < len(fc.LOTS_DEF):
            _, g, q, f = fc.LOTS_DEF[j]
        else:
            g, q, f = ("A" if j % 2 == 0 else "B"), 100, fmt_noms[j % len(fmt_noms)]
        lignes.append({"Lot": f"L{j + 1}", "Gamme": g, "Q (kg)": float(q), "Format": f})
    lots_df = st.data_editor(
        pd.DataFrame(lignes), hide_index=True, disabled=["Lot"], key=f"lots_{nb}",
        column_config={
            "Gamme": st.column_config.SelectboxColumn(options=list(fc.GAMMES), required=True,
                                                      help="A = tapioca blanc, B = tapioca jaune"),
            "Q (kg)": st.column_config.NumberColumn(min_value=1.0, format="%.1f"),
            "Format": st.column_config.SelectboxColumn(options=fmt_noms, required=True),
        })

# ------------------------------------------------------------------ SECTION 3 : CALCUL
with st.container(border=True):
    titre_section(3, "Lancer le calcul", "Calcule les séquences de toutes les méthodes avec les valeurs saisies")
    if st.button("Calculer l'ordonnancement", type="primary"):
        try:
            rend, reglage, debit, fmts, lots = fc.valider_saisies(rendement, postes, formats, lots_df)
            res = fc.resoudre(lots, reglage, debit, fmts, rend)
            res.update(lots=lots, noms_machines=[f"M{m} {postes.iloc[m - 1]['Nom']}" for m in range(1, 10)])
            st.session_state["res"] = res
        except ValueError as e:
            st.session_state.pop("res", None)
            st.error(str(e))

# ------------------------------------------------------------------ SECTION 4 : RÉSULTATS
res = st.session_state.get("res")
if res:
    lots, P, seqs, cmax = res["lots"], res["P"], res["seqs"], res["cmax"]
    noms_lots = [l[0] for l in lots]
    meilleur = min(cmax, key=cmax.get)
    gain = cmax["Ordre initial"] - cmax[meilleur]

    with st.container(border=True):
        titre_section(4, "Résultats", "Meilleure séquence, comparaison des méthodes et diagramme de Gantt")
        m1, m2, m3 = st.columns(3)
        m1.metric("Meilleure méthode", meilleur)
        m2.metric("Makespan minimal", f"{cmax[meilleur]:.2f} h")
        m3.metric("Gain par rapport à l'ordre initial", f"{gain:.2f} h",
                  delta=f"{100 * gain / cmax['Ordre initial']:.1f} %")
        st.markdown(f"**Séquence retenue ({meilleur}) :** " + " → ".join(noms_lots[j] for j in seqs[meilleur]))

        onglets = st.tabs(["📋 Matrice des durées", "⚖️ Comparaison des méthodes",
                           "📈 Diagramme de Gantt", "🧮 Détail de NEH"])

        with onglets[0]:
            st.caption("Durée (en heures) de chaque lot sur chaque machine ; 0 si la machine n'est pas dans la gamme.")
            st.dataframe(pd.DataFrame(P, index=noms_lots, columns=[f"M{m}" for m in range(1, 10)]).round(2))

        with onglets[1]:
            ref = cmax["Optimum exact"] if res["exact"] else min(cmax.values())
            df_comp = pd.DataFrame({
                "Méthode": list(seqs),
                "Séquence": ["-".join(noms_lots[j] for j in s) for s in seqs.values()],
                "Makespan (h)": [round(cmax[k], 2) for k in seqs],
                "Écart (h)": [round(cmax[k] - ref, 2) for k in seqs],
                "Écart (%)": [round(100 * (cmax[k] - ref) / ref, 2) for k in seqs],
            })
            st.dataframe(df_comp, hide_index=True)
            if res["exact"]:
                st.caption(f"Écarts calculés par rapport à l'optimum exact ({ref:.2f} h).")
            else:
                st.caption(f"Optimum exact non calculé au-delà de 8 lots : écarts par rapport à la meilleure "
                           f"méthode ({meilleur}).")

        with onglets[2]:
            noms_seq = list(seqs)
            choix = st.selectbox("Séquence à afficher", noms_seq, index=noms_seq.index(meilleur))
            st.pyplot(fc.gantt_figure(seqs[choix], P, noms_lots, res["noms_machines"], titre=choix))

        with onglets[3]:
            st.caption("Insertion pas à pas des lots, par durée totale décroissante.")
            st.code(res["log_neh"], language=None)

# ------------------------------------------------------------------ PRÉCISION EN BAS DE PAGE
st.divider()
st.markdown(
    f"<div style='background:rgba(47,129,247,0.15);color:#E8EEF9;padding:12px 16px;border-radius:8px;"
    f"border-left:6px solid {BLEU}'><b>Précision.</b> L'« atelier de production » désigne ici l'atelier de "
    "fabrication de tapioca : tapioca blanc (gamme A) et tapioca jaune (gamme B), organisé en flow shop de "
    "9 machines (M1 à M9). Toutes les durées sont exprimées en heures, et le makespan est la durée totale "
    "nécessaire pour produire l'ensemble des lots.</div>", unsafe_allow_html=True)

