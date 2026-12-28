"""Die schwachen Gegner als feste Strategien im Leduc-Spiel (und im Kuhn-Spiel für die Gegenprobe im Test)."""


def strategie(T, q: int, art: str):
    """Verhaltensstrategie des schwachen Gegners auf Platz q: je Informationsmenge die Wahrscheinlichkeit jedes Zuges.

    erhoeher: erhöhen ('r' bzw. beim Kuhn-Spiel 'b' = setzen oder mitgehen), sonst mitgehen. mitgeher: nie erhöhen, nie aufgeben
    ('c'; beim Kuhn-Spiel 'b' nur als Mitgehen auf ein Setzen, sonst 'p'). zufall: jeden erlaubten Zug gleich wahrscheinlich.
    Rückgabe im Format von gan_strategy (nur Platz q ist gefüllt)."""
    zeilen = []
    for i in range(T.ninfo[q]):
        acts = T.iacts[q][i]
        if art == "zufall":
            zeile = [1.0 / len(acts)] * len(acts)
        else:
            zug = _sture_wahl(T, q, i, art)
            zeile = [1.0 if a == zug else 0.0 for a in acts]
        zeilen.append(zeile)
    return zeilen


def _sture_wahl(T, q: int, i: int, art: str) -> str:
    acts = T.iacts[q][i]
    if "r" in acts or "c" in acts:                       # Leduc: f, c, r
        if art == "erhoeher":
            return "r" if "r" in acts else "c"
        return "c"
    verlauf = T.ilist[q][i][2]                           # Kuhn: p (passen/aufgeben), b (setzen/mitgehen)
    gesetzt = verlauf.endswith("b")
    if art == "erhoeher":
        return "b"
    return "b" if gesetzt else "p"
