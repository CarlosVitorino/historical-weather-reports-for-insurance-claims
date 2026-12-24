"""Metropolitan départements: code, name and the approximate position of the préfecture.

Météo-France publishes station data in one file per département. To find the stations near an address we load the
address's own département plus every département whose préfecture lies within NEIGHBOUR_KM: préfecture positions are
a proxy for "this département is close", so they only need to be roughly right (a few km).
"""
from ...geo import distance_mi

NEIGHBOUR_KM = 120

# code: (name, lat, lon of the préfecture)
DEPARTEMENTS: dict[str, tuple[str, float, float]] = {
    "01": ("Ain", 46.205, 5.225), "02": ("Aisne", 49.564, 3.620), "03": ("Allier", 46.566, 3.333),
    "04": ("Alpes-de-Haute-Provence", 44.092, 6.236), "05": ("Hautes-Alpes", 44.559, 6.079),
    "06": ("Alpes-Maritimes", 43.710, 7.262), "07": ("Ardèche", 44.735, 4.599), "08": ("Ardennes", 49.773, 4.720),
    "09": ("Ariège", 42.965, 1.607), "10": ("Aube", 48.297, 4.074), "11": ("Aude", 43.213, 2.351),
    "12": ("Aveyron", 44.350, 2.575), "13": ("Bouches-du-Rhône", 43.296, 5.370), "14": ("Calvados", 49.183, -0.371),
    "15": ("Cantal", 44.926, 2.440), "16": ("Charente", 45.648, 0.156), "17": ("Charente-Maritime", 46.160, -1.151),
    "18": ("Cher", 47.081, 2.399), "19": ("Corrèze", 45.267, 1.772), "2A": ("Corse-du-Sud", 41.919, 8.739),
    "2B": ("Haute-Corse", 42.697, 9.450), "21": ("Côte-d'Or", 47.322, 5.041), "22": ("Côtes-d'Armor", 48.514, -2.765),
    "23": ("Creuse", 46.171, 1.871), "24": ("Dordogne", 45.184, 0.722), "25": ("Doubs", 47.238, 6.024),
    "26": ("Drôme", 44.933, 4.892), "27": ("Eure", 49.027, 1.151), "28": ("Eure-et-Loir", 48.446, 1.489),
    "29": ("Finistère", 47.996, -4.102), "30": ("Gard", 43.837, 4.360), "31": ("Haute-Garonne", 43.605, 1.444),
    "32": ("Gers", 43.646, 0.586), "33": ("Gironde", 44.838, -0.579), "34": ("Hérault", 43.611, 3.877),
    "35": ("Ille-et-Vilaine", 48.117, -1.678), "36": ("Indre", 46.811, 1.691), "37": ("Indre-et-Loire", 47.394, 0.685),
    "38": ("Isère", 45.188, 5.725), "39": ("Jura", 46.675, 5.555), "40": ("Landes", 43.890, -0.500),
    "41": ("Loir-et-Cher", 47.586, 1.336), "42": ("Loire", 45.440, 4.387), "43": ("Haute-Loire", 45.043, 3.885),
    "44": ("Loire-Atlantique", 47.218, -1.554), "45": ("Loiret", 47.903, 1.909), "46": ("Lot", 44.448, 1.441),
    "47": ("Lot-et-Garonne", 44.203, 0.616), "48": ("Lozère", 44.518, 3.500), "49": ("Maine-et-Loire", 47.478, -0.563),
    "50": ("Manche", 49.116, -1.091), "51": ("Marne", 48.957, 4.365), "52": ("Haute-Marne", 48.111, 5.139),
    "53": ("Mayenne", 48.073, -0.770), "54": ("Meurthe-et-Moselle", 48.692, 6.184), "55": ("Meuse", 48.773, 5.161),
    "56": ("Morbihan", 47.658, -2.760), "57": ("Moselle", 49.119, 6.176), "58": ("Nièvre", 46.990, 3.159),
    "59": ("Nord", 50.629, 3.057), "60": ("Oise", 49.430, 2.081), "61": ("Orne", 48.432, 0.091),
    "62": ("Pas-de-Calais", 50.291, 2.777), "63": ("Puy-de-Dôme", 45.778, 3.087),
    "64": ("Pyrénées-Atlantiques", 43.295, -0.371), "65": ("Hautes-Pyrénées", 43.233, 0.078),
    "66": ("Pyrénées-Orientales", 42.699, 2.895), "67": ("Bas-Rhin", 48.573, 7.752), "68": ("Haut-Rhin", 48.079, 7.358),
    "69": ("Rhône", 45.764, 4.836), "70": ("Haute-Saône", 47.622, 6.155), "71": ("Saône-et-Loire", 46.307, 4.829),
    "72": ("Sarthe", 48.006, 0.199), "73": ("Savoie", 45.564, 5.918), "74": ("Haute-Savoie", 45.899, 6.129),
    "75": ("Paris", 48.857, 2.352), "76": ("Seine-Maritime", 49.443, 1.100), "77": ("Seine-et-Marne", 48.540, 2.660),
    "78": ("Yvelines", 48.801, 2.130), "79": ("Deux-Sèvres", 46.323, -0.459), "80": ("Somme", 49.894, 2.296),
    "81": ("Tarn", 43.929, 2.148), "82": ("Tarn-et-Garonne", 44.018, 1.355), "83": ("Var", 43.124, 5.928),
    "84": ("Vaucluse", 43.949, 4.806), "85": ("Vendée", 46.670, -1.426), "86": ("Vienne", 46.580, 0.340),
    "87": ("Haute-Vienne", 45.834, 1.261), "88": ("Vosges", 48.173, 6.449), "89": ("Yonne", 47.798, 3.567),
    "90": ("Territoire de Belfort", 47.640, 6.863), "91": ("Essonne", 48.629, 2.441),
    "92": ("Hauts-de-Seine", 48.892, 2.207), "93": ("Seine-Saint-Denis", 48.909, 2.440),
    "94": ("Val-de-Marne", 48.790, 2.455), "95": ("Val-d'Oise", 49.036, 2.063),
}


def km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return distance_mi(lat1, lon1, lat2, lon2) * 1.609344


def from_citycode(citycode: str | None) -> str | None:
    """INSEE commune code → département code ('75056' → '75', '2A004' → '2A'). Overseas codes (97x) → None."""
    if not citycode or len(citycode) != 5:
        return None
    dep = citycode[:2]
    return dep if dep in DEPARTEMENTS else None


def near(lat: float, lon: float, own: str | None, radius_km: float = NEIGHBOUR_KM) -> list[str]:
    """The département codes to load for a point: its own first, then the others by distance to their préfecture."""
    others = sorted((km(lat, lon, la, lo), code) for code, (_, la, lo) in DEPARTEMENTS.items() if code != own)
    return ([own] if own else []) + [code for d, code in others if d <= radius_km]


def in_metropole(lat: float, lon: float) -> bool:
    """A rough box around metropolitan France and Corsica (the order form rejects points outside it)."""
    return 41.2 <= lat <= 51.2 and -5.3 <= lon <= 9.7
