from urllib.parse import quote_plus

CUTS_WOMEN = {
    "hourglass": (["Robes cache-cœur et ceintures", "Pantalon taille haute, jambe droite ou évasée", "Jupe crayon ou trapèze"],
                  ["Coupes boîte sans structure", "Tissus trop amples qui cachent la taille"]),
    "pear": (["Épaules structurées, encolure bateau", "Pantalon large ou évasé taille haute", "Jupe trapèze ou portefeuille"],
             ["Poches et détails volumineux aux hanches", "Haut ajusté avec pantalon très moulant"]),
    "inverted_triangle": (["Pantalon large ou évasé pour équilibrer", "Jupes plissées ou volumineuses", "Encolure en V profond"],
                          ["Épaulettes et manches bouffantes", "Encolures bateau très larges"]),
    "rectangle": (["Créer des courbes : ceintures, péplum, superpositions", "Jupes plissées ou à volants", "Vestes cintrées"],
                  ["Coupes droites unies de haut en bas"]),
    "apple": (["Encolure en V, hauts fluides", "Vestes longues ouvertes, robes empire", "Pantalon droit ou évasé à taille confortable"],
              ["Tissus rigides serrés à la taille", "Détails volumineux autour du ventre"]),
}
CUTS_MEN = {
    "hourglass": (["Vestes cintrées, chemises ajustées au buste", "Pantalon droit"], ["Coupes très amples"]),
    "pear": (["Épaules structurées, veste à petites épaulettes", "Haut à rayures horizontales, pantalon foncé droit"], ["Pantalon serré aux cuisses"]),
    "inverted_triangle": (["Pantalon droit ou large", "Col rond ou polo"], ["Épaulettes marquées"]),
    "rectangle": (["Superpositions : veste + pull", "Vestes structurées", "Haut et bas de couleurs différentes"], ["Total look uni très ajusté"]),
    "apple": (["Chemises droites non serrées", "Vestes longues non cintrées", "Couleurs foncées sur le buste"], ["Tissus fins et moulants"]),
}
FACE = {
    "oval": {"glasses": "presque toutes les formes", "earrings": "tous les types", "neckline": "toutes les encolures"},
    "round": {"glasses": "montures rectangulaires ou anguleuses", "earrings": "longues et pendantes", "neckline": "col en V"},
    "square": {"glasses": "montures rondes ou ovales", "earrings": "rondes ou gouttes douces", "neckline": "col rond ou bateau"},
    "heart": {"glasses": "montures plus larges en bas, aviateur doux", "earrings": "gouttes, triangle vers le bas", "neckline": "col en V ou rond"},
    "diamond": {"glasses": "ovales ou œil de chat", "earrings": "créoles ou boutons", "neckline": "bateau ou col carré"},
    "long": {"glasses": "grandes montures hautes et larges", "earrings": "boutons ou créoles larges", "neckline": "col bateau ou roulé"},
}
JEWELRY_SIZE = {"high": "bijoux affirmés (pièces larges ou texturées)", "medium": "bijoux de taille moyenne",
                "low": "bijoux fins et délicats"}
TRENDS = [
    ("Jupe midi (au genou) ou maxi fluide", ["Women", "Both"]),
    ("Superpositions légères et transparentes", ["Women", "Both"]),
    ("Pièces brodées ou ornées", ["Women", "Both"]),
    ("Bijoux ou accessoires dorés", ["Women", "Men", "Both"]),
    ("Chaussures à talons ornés", ["Women", "Both"]),
    ("Touche de turquoise, de jaune souci ou de couleurs primaires", ["Women", "Men", "Both"]),
]
EVENTS = {
    "Daily casual": ["Jean ou pantalon fluide + haut simple", "Une pièce tendance (couleur, bijou)", "Baskets ou mocassins"],
    "Work or office": ["Pantalon ou jupe midi + chemise ou blazer", "Neutres de ta palette, un accent", "Chaussures fermées"],
    "Evening or party": ["Une pièce forte : robe, jupe ornée ou veste", "Métal de ta palette en bijoux", "Talons ou chaussures soignées"],
    "Sport or active": ["Tenue technique, couleurs de ta palette", "Baskets confortables"],
}


QUERY = {
    "Robes cache-cœur et ceintures": "robe cache-cœur", "Pantalon taille haute, jambe droite ou évasée": "pantalon taille haute évasé",
    "Jupe crayon ou trapèze": "jupe crayon", "Épaules structurées, encolure bateau": "haut col bateau",
    "Pantalon large ou évasé taille haute": "pantalon large taille haute", "Jupe trapèze ou portefeuille": "jupe portefeuille",
    "Pantalon large ou évasé pour équilibrer": "pantalon large", "Jupes plissées ou volumineuses": "jupe plissée",
    "Encolure en V profond": "haut col en V", "Créer des courbes : ceintures, péplum, superpositions": "haut péplum",
    "Jupes plissées ou à volants": "jupe plissée", "Vestes cintrées": "veste cintrée",
    "Encolure en V, hauts fluides": "blouse fluide col en V", "Vestes longues ouvertes, robes empire": "robe empire",
    "Pantalon droit ou évasé à taille confortable": "pantalon droit taille élastique",
    "Vestes cintrées, chemises ajustées au buste": "chemise cintrée", "Pantalon droit": "pantalon droit",
    "Épaules structurées, veste à petites épaulettes": "veste structurée",
    "Haut à rayures horizontales, pantalon foncé droit": "pull rayé", "Pantalon droit ou large": "pantalon large",
    "Col rond ou polo": "polo", "Superpositions : veste + pull": "veste légère", "Vestes structurées": "blazer",
    "Haut et bas de couleurs différentes": "pantalon chino", "Chemises droites non serrées": "chemise droite",
    "Vestes longues non cintrées": "veste longue", "Couleurs foncées sur le buste": "pull foncé",
    "Jupe midi (au genou) ou maxi fluide": "jupe midi fluide", "Superpositions légères et transparentes": "haut transparent léger",
    "Pièces brodées ou ornées": "robe brodée", "Bijoux ou accessoires dorés": "bijou doré",
    "Chaussures à talons ornés": "chaussures talons ornés",
    "Touche de turquoise, de jaune souci ou de couleurs primaires": "accessoire turquoise",
}


def shop_link(label: str, gender: str) -> str:
    g = "homme" if gender == "Men" else "femme"
    return "https://www.google.com/search?tbm=shop&q=" + quote_plus(f"{QUERY.get(label, label)} {g}")


def build_guide(morph_shape: str, face_shape: str, gender: str, occasion: str,
                palette: dict) -> dict:
    cuts = (CUTS_MEN if gender == "Men" else CUTS_WOMEN)[morph_shape]
    shapes = FACE[face_shape]
    return {
        "cuts_favor": [{"piece": p, "link": shop_link(p, gender)} for p in cuts[0]],
        "cuts_avoid": cuts[1],
        "accessories": {
            "metals": palette["metals"],
            "jewelry_size": JEWELRY_SIZE[palette["contrast"]],
            "glasses": shapes["glasses"], "earrings": shapes["earrings"], "neckline": shapes["neckline"],
        },
        "trends_2027": [{"piece": t, "link": shop_link(t, gender)} for t, g in TRENDS if gender in g],
        "event": {"occasion": occasion, "ideas": EVENTS[occasion]},
    }