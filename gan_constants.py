"""Konstanten: Gegner, Vertrauensstufen, Rechengrößen, Farben und Presets."""

# Die drei schwachen Gegner (Schlüssel im Permalink) und ihre Namen in der Oberfläche.
GEGNER = ("erhoeher", "mitgeher", "zufall")
GEGNER_NAMEN = {"erhoeher": "erhöht immer", "mitgeher": "geht immer mit", "zufall": "spielt zufällig"}
# Als Relativsatz hinter "der Gegner," (Verdikte).
GEGNER_RELATIV = {"erhoeher": "der immer erhöht", "mitgeher": "der immer mitgeht", "zufall": "der zufällig spielt"}
GEGNER_BESCHREIBUNG = {
    "erhoeher": "Er erhöht bei jeder Gelegenheit. Darf er nicht mehr erhöhen, geht er mit.",
    "mitgeher": "Er gibt nie auf und erhöht nie: er geht mit oder schiebt.",
    "zufall": "Er wählt unter den erlaubten Zügen jeden gleich wahrscheinlich.",
}
DEFAULT_GEGNER = "erhoeher"

# Vertrauen a: Anteil der Hände, in denen sich der Gegner laut Annahme an seine Schwäche hält. Stufen von 0 bis 1 (21 Werte).
A_STUFEN = tuple(round(k / 20, 2) for k in range(21))
DEFAULT_A = 0.25

FRONT_PUNKTE = 40          # Stützstellen der Grenzkurve (Mehrgewinn) und der Mischkurve (Münze), ohne den Nullpunkt
SPALTEN_EPS = 1e-9         # Spielraum der zweiten LP-Stufe ("optimal" = bis auf diesen Betrag)
LAGEN_JE_SITZ = 3          # höchstens so viele Lagen je Sitz in Ansicht 2
LAGEN_MIN_WEG = 0.01       # eine Lage muss in mindestens 1 % der Hände vorkommen
LAGEN_MIN_UNTERSCHIED = 0.05   # und sich um mindestens 5 Prozentpunkte unterscheiden (halbe Summe der Abstände)

RANG_NAMEN = ("Bube", "Dame", "König")
SITZ_NAMEN = ("Sie fangen an", "Der Gegner fängt an")

# Ab diesem Verhältnis (Ausnutzbarkeit Mischen zu beschränkter Antwort bei gleichem Mehrgewinn) nennt das Verdikt den Vorteil deutlich.
VERHAELTNIS_DEUTLICH = 2.0

COLOR_RNR = "#2F6B65"
COLOR_MIX = "#d1822a"
COLOR_FULL = "rgba(120,120,120,0.6)"
COLOR_EQ = "#4c78a8"

PRESETS = {
    "Viel Gewinn, wenig Risiko": {"gegner": "erhoeher", "a": 0.25},
    "Alles auf den Gegner": {"gegner": "erhoeher", "a": 1.0},
    "Beim Zufallsspieler teurer": {"gegner": "zufall", "a": 0.5},
}
PRESET_HELP = {
    "Viel Gewinn, wenig Risiko": "Der Gegner erhöht immer. Mit Vertrauen 0,25 holt die beschränkte Antwort schon den größten Teil des vollen Mehrgewinns.",
    "Alles auf den Gegner": "Vertrauen 1: die beste Antwort auf den Gegner, der immer erhöht. Mehr Gewinn gibt es nicht; unter den Stufen des Reglers ist hier auch die Ausnutzbarkeit am größten.",
    "Beim Zufallsspieler teurer": "Gegen den Zufallsspieler kostet derselbe Anteil des Mehrgewinns in Chips mehr Ausnutzbarkeit als gegen die beiden sturen Gegner.",
}
