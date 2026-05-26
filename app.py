import streamlit as st
import pandas as pd
from SPARQLWrapper import SPARQLWrapper, JSON
from streamlit_folium import st_folium
import folium

# 1. Configuration de l'interface Streamlit
st.set_page_config(page_title="Explorateur PeriodO Interactif", layout="wide")
st.title("Explorateur Temporel & Spatial : Dataset PeriodO")
st.markdown("Filtrez les périodes avec précision et cliquez sur une ligne pour afficher tous les pays associés sur la carte.")

# 2. Connexion à Fuseki
sparql = SPARQLWrapper("http://localhost:3030/periodo/query")

# Requête SPARQL optimisée avec GROUP_CONCAT pour fusionner les pays
requete = """
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX periodo: <http://n2t.net/ark:/99152/p0v#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX time: <http://www.w3.org/2006/time#>

SELECT ?prefLabel 
       (SAMPLE(?labelFrRaw) AS ?labelFr) 
       (SAMPLE(?anneeDebutRaw) AS ?anneeDebut) 
       (SAMPLE(?anneeFinRaw) AS ?anneeFin) 
       (GROUP_CONCAT(DISTINCT ?descRaw; separator=", ") AS ?desc)
WHERE {
  ?period rdf:type skos:Concept ;
          periodo:spatialCoverageDescription ?descRaw ;
          skos:prefLabel ?prefLabel ;
          skos:altLabel ?altLabelEn .
  
  # On garde les concepts qui touchent au moins à la France
  FILTER(CONTAINS(LCASE(?descRaw), "france"))

  # Début de l'intervalle
  OPTIONAL {
    ?period time:intervalStartedBy ?intervalleDebut .
    ?intervalleDebut time:hasDateTimeDescription ?descDebut .
    OPTIONAL { ?descDebut periodo:earliestYear ?earliestD . }
    OPTIONAL { ?descDebut time:year ?yearD . }
    BIND(IF(BOUND(?earliestD), ?earliestD, ?yearD) AS ?anneeDebutRaw)
  }

  # Fin de l'intervalle
  OPTIONAL {
    ?period time:intervalFinishedBy ?intervalleFin .
    ?intervalleFin time:hasDateTimeDescription ?descFin .
    OPTIONAL { ?descFin periodo:earliestYear ?earliestF . }
    OPTIONAL { ?descFin time:year ?yearF . }
    BIND(IF(BOUND(?earliestF), ?earliestF, ?yearF) AS ?anneeFinRaw)
  }
}
GROUP BY ?prefLabel
ORDER BY ?anneeDebut
"""

sparql.setQuery(requete)
sparql.setReturnFormat(JSON)

@st.cache_data
def charger_donnees():
    resultats = sparql.query().convert()
    donnees = []
    
    for r in resultats["results"]["bindings"]:
        titre_en = r["prefLabel"]["value"] if "prefLabel" in r else "Inconnu"
        titre_fr = r["labelFr"]["value"] if "labelFr" in r else titre_en
        zone = r["desc"]["value"] if "desc" in r else "France"
        
        try:
            debut = int(r["anneeDebut"]["value"]) if "anneeDebut" in r else -1000
        except (ValueError, KeyError):
            debut = -1000
            
        try:
            fin = int(r["anneeFin"]["value"]) if "anneeFin" in r else 2026
        except (ValueError, KeyError):
            fin = 2026
            
        donnees.append({
            "Période": titre_en,
            "Année Début": debut,
            "Année Fin": fin,
            "Étendue Spatiale": zone
        })
        
    return pd.DataFrame(donnees)

# Dictionnaire de géocodage étendu intégrant TOUTE votre liste de pays et entités géographiques
# Format : "nom_en_minuscules": [Latitude, Longitude, Zoom_Conseillé]
COORDONNEES_PAYS = {
    # Europe Occidentale & Méditerranée
    "france": [46.2276, 2.2137, 5],
    "paris (france)": [48.8566, 2.3522, 10],
    "provence (france)": [43.9352, 6.0679, 7],
    "saint-nazaire (france)": [47.2734, -2.2138, 11],
    "clermont-ferrand (france)": [45.7772, 3.0870, 11],
    "gaul": [46.5000, 2.5000, 5],
    "germany": [51.1657, 10.4515, 5],
    "prussia": [52.5200, 13.4050, 5], # Centré sur Berlin/Ancienne Prusse
    "italy": [41.8719, 12.5674, 5],
    "sicily": [37.5990, 14.0154, 7],
    "spain": [40.4637, -3.7492, 5],
    "portugal": [39.3999, -8.2245, 6],
    "belgium": [50.5039, 4.4699, 7],
    "switzerland": [46.8182, 8.2275, 7],
    "austria": [47.5162, 14.5501, 6],
    "bohemia": [49.8175, 15.4730, 6],
    "flanders": [51.0500, 4.3000, 7],
    "holland": [52.1326, 5.2913, 7],
    "the netherlands": [52.1326, 5.2913, 7],
    "spanish netherlands": [50.8503, 4.3517, 7],
    "malta": [35.9375, 14.3754, 9],

    # Îles Britanniques
    "britain": [55.3781, -3.4360, 5],
    "great britain": [55.3781, -3.4360, 5],
    "england": [52.3555, -1.1743, 6],
    "scotland": [56.4907, -4.2026, 6],
    "ireland": [53.4129, -8.2439, 6],

    # Europe du Nord & de l'Est
    "sweden": [60.1282, 18.6435, 4],
    "denmark": [56.2639, 9.5018, 6],
    "poland": [51.9194, 19.1451, 5],
    "russia": [61.5240, 105.3188, 3],
    "hungary": [47.1625, 19.5033, 6],
    "europe": [48.5260, 15.2551, 3],

    # Moyen-Orient, Afrique & Empires Historiques
    "turkey": [38.9637, 35.2433, 5],
    "syria": [34.8021, 38.9968, 6],
    "palestine": [31.9522, 35.2332, 7],
    "arabia": [23.8859, 45.0792, 5],
    "persia": [32.4279, 53.6880, 5],
    "egypt": [26.8206, 30.8025, 5],
    "greece": [39.0742, 21.8243, 6],
    "asia minor": [38.9637, 35.2433, 5],
    "cyprus": [35.1264, 33.4299, 8],
    "tunisia": [33.8869, 9.5375, 6],
    "africa": [1.0000, 17.0000, 3],
    "eastern empire": [41.0082, 28.9784, 5],
    "greek empire": [39.0742, 21.8243, 6],
    "empire of the caliphs": [33.3152, 44.3661, 4],
    "ottoman empire": [41.0082, 28.9784, 4],

    # Asie & Amériques
    "china": [35.8617, 104.1954, 3],
    "india": [20.5937, 78.9629, 4],
    "america": [37.0902, -95.7129, 4],
    "united states of america": [37.0902, -95.7129, 4],
    "republic of america": [37.0902, -95.7129, 4],
    "north american colonies": [40.0000, -75.0000, 4],
    "mexico": [23.6345, -102.5528, 4],
    "spanish america": [1.0000, -75.0000, 3],
    "cuba": [21.5218, -77.7812, 7],
    "hispaniola": [19.0000, -71.0000, 7], # Haïti / Rép. Dominicaine
    "orinoco river": [8.0000, -64.0000, 6], # Fleuve Orénoque (Venezuela)
    "brazil": [-14.2350, -51.9253, 4],
    "st. domingo": [18.4861, -69.9312, 8], # Saint-Domingue

    # Éléments Globaux
    "the world": [20.0000, -30.0000, 2],
    "elsewhere": [0.0000, 0.0000, 2]
}

try:
    df = charger_donnees()
    
    if not df.empty:
        min_absolu = int(df["Année Début"].min())
        max_absolu = int(df["Année Fin"].max())
        
        col_input1, col_input2 = st.columns(2)
        
        if "start_year" not in st.session_state:
            st.session_state.start_year = max(min_absolu, -500)
        if "end_year" not in st.session_state:
            st.session_state.end_year = min(max_absolu, 2026)

        with col_input1:
            annee_debut_input = st.number_input("Année de début précise :", min_value=min_absolu, max_value=max_absolu, value=st.session_state.start_year, step=1)
        with col_input2:
            annee_fin_input = st.number_input("Année de fin précise :", min_value=min_absolu, max_value=max_absolu, value=st.session_state.end_year, step=1)

        slider_val = st.slider("Ajustement rapide par curseur :", min_value=min_absolu, max_value=max_absolu, value=(annee_debut_input, annee_fin_input), step=10)
        final_min, final_max = slider_val

        df_filtre = df[(df["Année Fin"] >= final_min) & (df["Année Début"] <= final_max)]

        col_gauche, col_droite = st.columns([3, 2])

        with col_gauche:
            st.markdown(f"### {len(df_filtre)} période(s) active(s) :")
            st.info("Cliquez sur une ligne du tableau pour afficher tous les pays de son étendue spatiale.")
            
            selection = st.dataframe(df_filtre, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row")

        # Configuration de la carte par défaut
        lat_centre, lon_centre, zoom_depart = 46.2276, 2.2137, 4
        nom_periode_carte = "Sélectionnez une période"
        liste_pays = []

        if selection and len(selection.selection.rows) > 0:
            index_selectionne = selection.selection.rows[0]
            ligne_choisie = df_filtre.iloc[index_selectionne]
            nom_periode_carte = f"{ligne_choisie['Période']} ({ligne_choisie['Année Début']} à {ligne_choisie['Année Fin']})"
            
            # Découpage et standardisation du texte (gestion des séparateurs complexes : . , & and)
            raw_zone = str(ligne_choisie["Étendue Spatiale"]).lower()
            raw_zone = raw_zone.replace('.', ',').replace('&', ',').replace(' and ', ', ')
            liste_pays = [p.strip() for p in raw_zone.split(",") if p.strip()]

        with col_droite:
            st.markdown(f"### Carte d'étendue : {nom_periode_carte}")
            
            m = folium.Map(location=[lat_centre, lon_centre], zoom_start=zoom_depart, control_scale=True)
            
            if selection and len(selection.selection.rows) > 0:
                points_ajoutes = 0
                
                for pays in liste_pays:
                    pays_trouve = None
                    
                    # Correspondance stricte ou partielle
                    if pays in COORDONNEES_PAYS:
                        pays_trouve = pays
                    else:
                        for key in COORDONNEES_PAYS.keys():
                            if key in pays or pays in key:
                                pays_trouve = key
                                break
                    
                    if pays_trouve:
                        coords = COORDONNEES_PAYS[pays_trouve]
                        couleur = "red" if points_ajoutes == 0 else "blue"
                        
                        folium.Marker(
                            [coords[0], coords[1]], 
                            popup=f"{ligne_choisie['Période']} - {pays_trouve.title()}", 
                            tooltip=pays_trouve.title(),
                            icon=folium.Icon(color=couleur, icon="info-sign" if "france" in pays_trouve else "map-marker")
                        ).add_to(m)
                        
                        # Ajustement initial sur la première zone trouvée
                        if points_ajoutes == 0:
                            m.location = [coords[0], coords[1]]
                            m.zoom_start = coords[2]
                        
                        points_ajoutes += 1
                
                # Grand dézoom si l'étendue comporte beaucoup de pays ou des pays lointains (ex: Cuba, Chine)
                if points_ajoutes > 2 or any(p in ["china", "russia", "brazil", "cuba", "america"] for p in liste_pays):
                    m.location = [25.0000, -10.0000]
                    m.zoom_start = 2
                    
                if points_ajoutes == 0:
                    st.warning(f"⚠️ Zones non répertoriées dans le dictionnaire : {liste_pays}")
            
            st_folium(m, width=500, height=450, key="map")
            
    else:
        st.info("Aucune donnée disponible pour cette sélection.")

except Exception as e:
    st.error(f"Erreur technique : {e}")