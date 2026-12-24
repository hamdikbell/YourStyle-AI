LABELS = {
    "Women": {"hourglass": "Sablier", "pear": "Poire (triangle)", "inverted_triangle": "Triangle inversé",
              "rectangle": "Rectangle", "apple": "Pomme (ovale)"},
    "Men": {"hourglass": "Trapèze", "pear": "Triangle", "inverted_triangle": "Triangle inversé",
            "rectangle": "Rectangle", "apple": "Ovale"},
}
QUESTIONS = {
    "hips": {"label": "Tes hanches par rapport à tes épaules ?",
             "options": {"wider": "Plus larges", "equal": "Similaires", "narrower": "Moins larges"}},
    "waist": {"label": "Ta taille ?",
              "options": {"marked": "Marquée (elle rentre)", "straight": "Plutôt droite",
                          "rounded": "Plus ronde que les hanches"}},
}


def shape_from_answers(hips: str, waist: str) -> str:
    if waist == "rounded":
        return "apple"
    if hips == "wider":
        return "pear"
    if hips == "narrower":
        return "inverted_triangle"
    return "hourglass" if waist == "marked" else "rectangle"


def label(shape: str, gender: str) -> str:
    return LABELS["Men" if gender == "Men" else "Women"][shape]