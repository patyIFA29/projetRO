# -*- coding: utf-8 -*-
"""
app.py - Application web (Streamlit) : ordonnancement de l'atelier de tapioca (flow shop à 9 machines)

Lancer en local :   streamlit run app.py
Les calculs viennent de flowshop_core.py 
"""
import pandas as pd
import streamlit as st

import flowshop_core as fc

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

NOMS = ["Épluchage" ,"lavage", "Râpage", "Pressage", "Cuisson-granulation",
         "Coloration", "Séchage", "Emballage", "Étiquetage"]

# ------------------------------------------------------------------ 1. POSTES ET FORMATS
st.header("1. Postes et formats")
rendement = st.number_input("Rendement (Q = rendement × R)", min_value=0.01, max_value=1.0,
                            value=float(fc.RENDEMENT_DEF), step=0.01, format="%.2f")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Réglages et débits des postes")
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
    st.subheader("Formats")
    df_formats = pd.DataFrame(
        {k: {"Poids (kg)": v["poids_kg"], "Débit emballage (u/h)": float(v["debit_emb"]),
             "Débit étiquetage (u/h)": float(v["debit_etiq"])} for k, v in fc.FORMATS_DEF.items()}).T
    df_formats.index.name = "Format"
    formats = st.data_editor(df_formats, key="formats", column_config={
        "Poids (kg)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Débit emballage (u/h)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
        "Débit étiquetage (u/h)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
    })
    st.caption("Gamme A (blanc) : sans M6 (coloration). Gamme B (jaune) : toutes les machines.")

# ------------------------------------------------------------------ 2. LOTS
st.header("2. Lots")
nb = st.number_input("Nombre de lots", min_value=2, max_value=30, value=len(fc.LOTS_DEF), step=1)
nb = int(nb)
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

# ------------------------------------------------------------------ CALCUL
if st.button("Calculer l'ordonnancement", type="primary"):
    try:
        rend, reglage, debit, fmts, lots = fc.valider_saisies(rendement, postes, formats, lots_df)
        res = fc.resoudre(lots, reglage, debit, fmts, rend)
        res.update(lots=lots, noms_machines=[f"M{m} {postes.iloc[m - 1]['Nom']}" for m in range(1, 10)])
        st.session_state["res"] = res
    except ValueError as e:
        st.session_state.pop("res", None)
        st.error(str(e))

# ------------------------------------------------------------------ 3. RÉSULTATS
res = st.session_state.get("res")
if res:
    lots, P, seqs, cmax = res["lots"], res["P"], res["seqs"], res["cmax"]
    noms_lots = [l[0] for l in lots]
    st.header("3. Résultats")

    st.subheader("Matrice des durées (heures)")
    df_P = pd.DataFrame(P, index=noms_lots, columns=[f"M{m}" for m in range(1, 10)]).round(2)
    st.dataframe(df_P)

    st.subheader("Comparaison des méthodes")
    ref = cmax["Optimum exact"] if res["exact"] else min(cmax.values())
    df_comp = pd.DataFrame({
        "Méthode": list(seqs),
        "Séquence": ["-".join(noms_lots[j] for j in s) for s in seqs.values()],
        "Makespan (h)": [round(cmax[k], 2) for k in seqs],
        "Écart (h)": [round(cmax[k] - ref, 2) for k in seqs],
        "Écart (%)": [round(100 * (cmax[k] - ref) / ref, 2) for k in seqs],
    })
    st.dataframe(df_comp, hide_index=True)
    meilleur = min(cmax, key=cmax.get)
    if res["exact"]:
        st.caption(f"Écarts calculés par rapport à l'optimum exact ({ref:.2f} h).")
    else:
        st.caption(f"Optimum exact non calculé au-delà de 8 lots : écarts par rapport à la meilleure méthode ({meilleur}).")

    st.subheader("Diagramme de Gantt")
    noms_seq = list(seqs)
    choix = st.selectbox("Séquence à afficher", noms_seq, index=noms_seq.index(meilleur))
    fig = fc.gantt_figure(seqs[choix], P, noms_lots, res["noms_machines"], titre=choix)
    st.pyplot(fig)

    with st.expander("Détail de la méthode NEH (insertion pas à pas)"):
        st.code(res["log_neh"], language=None)
