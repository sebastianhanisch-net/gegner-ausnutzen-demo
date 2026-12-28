"""Die linearen Programme des Stücks: beschränkte Antwort, bestes Gleichgewicht gegen den Gegner, am wenigsten ausnutzbare beste
Antwort, die Grenzkurve und die günstigsten Mischungen. Grundlage ist die Sequenzform (gan_seqform).

Bezeichnungen aus Sicht eines Sitzes p (Zeilen: die eigenen Sequenzen):
  x  Realisierungsplan von p (E x = e, x >= 0)
  c  Ertrag je Sequenz gegen den festen Gegner, c = M y_fix, so dass c·x der Ertrag gegen ihn ist
  q  Dualvariablen der besten Antwort des Gegners: F^T q <= M^T x, dann ist q[0] <= min_y x^T M y (beim Maximieren gleich)
Die beschränkte Antwort mit Vertrauen a ist max a·c·x + (1 - a)·q[0] (Johanson, Zinkevich, Bowling 2007): der Gegner spielt mit
Anteil a seine Schwäche und antwortet mit Anteil 1 - a bestmöglich.

Viele Lösungen können gleich gut sein. Deshalb zwei Stufen: nach der Zielstufe wird unter den optimalen Lösungen noch einmal optimiert
(Vertrauen a > 0: die am wenigsten ausnutzbare; a = 0: das gegen den Gegner beste Gleichgewicht). So hängt keine angezeigte Zahl daran,
welche Lösung der Löser zufällig liefert."""

from dataclasses import dataclass

import numpy as np

from gan_constants import SPALTEN_EPS as EPS

_OPTIONEN = {"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10}


def _linprog(c, A_ub, b_ub, A_eq, b_eq, bounds):
    from scipy import optimize, sparse

    res = optimize.linprog(c, A_ub=sparse.csr_matrix(A_ub), b_ub=b_ub, A_eq=sparse.csr_matrix(A_eq), b_eq=b_eq, bounds=bounds,
                           method="highs", options=_OPTIONEN)
    if res.status != 0:                                  # einzelne Fälle: mit den Standardtoleranzen erneut
        res = optimize.linprog(c, A_ub=sparse.csr_matrix(A_ub), b_ub=b_ub, A_eq=sparse.csr_matrix(A_eq), b_eq=b_eq, bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP nicht gelöst: {res.message}")
    return res


@dataclass(frozen=True)
class Loesung:
    x: np.ndarray       # Realisierungsplan des eigenen Sitzes
    wert: float         # Wert der Zielstufe


class Sitz:
    """Ein Sitz p: Auszahlungsmatrix M aus seiner Sicht, Nebenbedingungen E (eigene) und F (Gegner)."""

    def __init__(self, sf, p: int):
        M = sf.dense_A()
        E, F = sf.E.astype(float), sf.F.astype(float)
        if p == 1:
            M, E, F = -M.T, F, E
        self.p, self.M, self.E, self.F = p, M, E, F
        self.n, self.m = M.shape
        self.r = F.shape[0]
        self._wert = None

    # --- Bausteine -------------------------------------------------------------------------------------------------------------

    def _rahmen(self):
        """Grundbedingungen: Variablen (x, q); F^T q <= M^T x, E x = e, x >= 0."""
        A_ub = np.hstack([-self.M.T, self.F.T])
        b_ub = np.zeros(self.m)
        A_eq = np.hstack([self.E, np.zeros((self.E.shape[0], self.r))])
        b_eq = np.zeros(self.E.shape[0])
        b_eq[0] = 1.0
        grenzen = [(0, None)] * self.n + [(None, None)] * self.r
        return A_ub, b_ub, A_eq, b_eq, grenzen

    def _zeile(self, coef_x, coef_q0) -> np.ndarray:
        z = np.zeros(self.n + self.r)
        z[: self.n] = coef_x
        z[self.n] = coef_q0
        return z

    def maximiere(self, coef_x, coef_q0, mindestens=()) -> Loesung:
        """max coef_x·x + coef_q0·q[0]; `mindestens` = Liste von Zeilen (coef_x, coef_q0, Schwelle): coef_x·x + coef_q0·q[0] >= Schwelle."""
        A_ub, b_ub, A_eq, b_eq, grenzen = self._rahmen()
        if mindestens:
            A_ub = np.vstack([A_ub] + [-self._zeile(cx, cq) for cx, cq, _ in mindestens])
            b_ub = np.concatenate([b_ub, [-s for _, _, s in mindestens]])
        res = _linprog(-self._zeile(coef_x, coef_q0), A_ub, b_ub, A_eq, b_eq, grenzen)
        return Loesung(np.maximum(res.x[: self.n], 0.0), float(-res.fun))

    def spielwert(self) -> float:
        """Wert des Spiels aus Sicht dieses Sitzes (einmal gerechnet)."""
        if self._wert is None:
            self._wert = self.maximiere(np.zeros(self.n), 1.0).wert
        return self._wert

    # --- die Antworten ---------------------------------------------------------------------------------------------------------

    def beschraenkt(self, c, a: float) -> np.ndarray:
        """Beschränkte Antwort mit Vertrauen a: unter den optimalen die am wenigsten ausnutzbare; bei a = 0 das gegen c beste Gleichgewicht."""
        if a <= 0:
            v = self.spielwert()
            return self.maximiere(c, 0.0, [(np.zeros(self.n), 1.0, v - EPS)]).x
        erste = self.maximiere(a * c, 1.0 - a)
        stufe = [(a * c, 1.0 - a, erste.wert - EPS)]
        return self.maximiere(np.zeros(self.n), 1.0, stufe).x

    def beschraenkt_anderes_ende(self, c, a: float) -> np.ndarray:
        """Unter den optimalen Lösungen die mit dem größten Ertrag gegen c (für die Spanne bei mehrdeutigen Stufen, 0 < a < 1)."""
        erste = self.maximiere(a * c, 1.0 - a)
        stufe = [(a * c, 1.0 - a, erste.wert - EPS)]
        gewinn = self.maximiere(c, 0.0, stufe)
        stufe.append((c, 0.0, gewinn.wert - EPS))
        return self.maximiere(np.zeros(self.n), 1.0, stufe).x

    def schlechtestes_gleichgewicht(self, c) -> np.ndarray:
        v = self.spielwert()
        return self.maximiere(-c, 0.0, [(np.zeros(self.n), 1.0, v - EPS)]).x

    def min_ertrag(self, x) -> float:
        """min_y x^T M y: der Ertrag gegen die beste Antwort auf x (dynamisches Programm über die Sequenzen des Gegners, ohne LP).
        F hat je Zeile eine -1 (Elternsequenz) und +1 (Folgesequenzen); Informationsmengen von unten nach oben."""
        wert = np.asarray(self.M.T @ x, dtype=float).copy()
        for zeile in range(self.r - 1, 0, -1):
            eltern = int(np.flatnonzero(self.F[zeile] < 0)[0])
            folgen = np.flatnonzero(self.F[zeile] > 0)
            wert[eltern] += min(wert[f] for f in folgen)
        return float(wert[0])

    def ausnutzbarkeit(self, x) -> float:
        return self.spielwert() - self.min_ertrag(x)


# --- Zwei Sitze zusammen ----------------------------------------------------------------------------------------------------------


def grenzpunkt(sitze, ertraege, basis, ziel: float):
    """Kleinste mittlere Ausnutzbarkeit, mit der beide Sitze zusammen im Mittel mindestens `ziel` Mehrgewinn holen (ein LP über beide Sitze).

    Rückgabe (Ausnutzbarkeit, [x0, x1]). `ertraege[p]` ist c von Sitz p, `basis[p]` der Ertrag des besten Gleichgewichts gegen den Gegner."""
    s0, s1 = sitze
    n0, n1 = s0.n + s0.r, s1.n + s1.r
    teile = []
    for s in sitze:
        teile.append(s._rahmen())
    A_ub = np.zeros((teile[0][0].shape[0] + teile[1][0].shape[0] + 1, n0 + n1))
    A_eq = np.zeros((teile[0][2].shape[0] + teile[1][2].shape[0], n0 + n1))
    b_ub = np.zeros(A_ub.shape[0])
    b_eq = np.zeros(A_eq.shape[0])
    r_ub, r_eq, spalte = 0, 0, 0
    grenzen = []
    for (ub, bub, eq, beq, gr), breite in zip(teile, (n0, n1)):
        A_ub[r_ub: r_ub + ub.shape[0], spalte: spalte + breite] = ub
        b_ub[r_ub: r_ub + ub.shape[0]] = bub
        A_eq[r_eq: r_eq + eq.shape[0], spalte: spalte + breite] = eq
        b_eq[r_eq: r_eq + eq.shape[0]] = beq
        grenzen += gr
        r_ub, r_eq, spalte = r_ub + ub.shape[0], r_eq + eq.shape[0], spalte + breite
    zeile = np.zeros(n0 + n1)                          # -(c0 x0 + c1 x1)/2 <= -(ziel + (basis0 + basis1)/2)
    zeile[: s0.n] = -ertraege[0] / 2
    zeile[n0: n0 + s1.n] = -ertraege[1] / 2
    A_ub[-1] = zeile
    b_ub[-1] = -(ziel + (basis[0] + basis[1]) / 2 - EPS)
    ziel_vektor = np.zeros(n0 + n1)
    ziel_vektor[s0.n] = -0.5
    ziel_vektor[n0 + s1.n] = -0.5
    res = _linprog(ziel_vektor, A_ub, b_ub, A_eq, b_eq, grenzen)
    x0 = np.maximum(res.x[: s0.n], 0.0)
    x1 = np.maximum(res.x[n0: n0 + s1.n], 0.0)
    ausnutz = (s0.spielwert() + s1.spielwert()) / 2 - float(-res.fun)
    return ausnutz, [x0, x1]


def _mischteil(sitz: Sitz, c, br_wert: float, muenze: float | None):
    """Bedingungen einer Mischung von Sitz p in den Variablen (y1, y0, q0, qm, a): y1 = a mal beste Antwort gegen c, y0 = (1 - a) mal
    Gleichgewicht, q0 und qm die Dualvariablen der besten Antwort des Gegners auf y0 und auf die Mischung y1 + y0. Weil a als Variable in
    den skalierten Plänen steckt, bleibt alles linear. `muenze` hält a fest (None: a wird mitgewählt)."""
    n, r, m, k = sitz.n, sitz.r, sitz.m, sitz.E.shape[0]
    breite = 2 * n + 2 * r + 1
    y1, y0, q0, qm, a = slice(0, n), slice(n, 2 * n), slice(2 * n, 2 * n + r), slice(2 * n + r, 2 * n + 2 * r), breite - 1
    A_ub = np.zeros((2 * m + 2, breite))
    b_ub = np.zeros(2 * m + 2)
    A_ub[:m, y0] = -sitz.M.T                             # y0: Gegner antwortet bestmöglich (F^T q0 <= M^T y0)
    A_ub[:m, q0] = sitz.F.T
    A_ub[m:2 * m, y1] = -sitz.M.T                        # dasselbe für die Mischung
    A_ub[m:2 * m, y0] = -sitz.M.T
    A_ub[m:2 * m, qm] = sitz.F.T
    v = sitz.spielwert()
    A_ub[2 * m, 2 * n] = -1                              # y0 ist ein Gleichgewicht: q0[0] >= (1 - a) v
    A_ub[2 * m, a] = -(v - EPS)
    b_ub[2 * m] = -(v - EPS)
    A_ub[2 * m + 1, y1] = -c                             # y1 ist eine beste Antwort auf c: c y1 >= a br
    A_ub[2 * m + 1, a] = br_wert - EPS
    A_eq = np.zeros((2 * k, breite))
    b_eq = np.zeros(2 * k)
    A_eq[:k, y1] = sitz.E                                # E y1 = a e
    A_eq[0, a] = -1.0
    A_eq[k:, y0] = sitz.E                                # E y0 = (1 - a) e
    A_eq[k, a] = 1.0
    b_eq[k] = 1.0
    grenzen = ([(0, None)] * (2 * n) + [(None, None)] * (2 * r) + [(0.0, 1.0) if muenze is None else (muenze, muenze)])
    return A_ub, b_ub, A_eq, b_eq, grenzen


def _realisierungsplan(sitz: Sitz, werte) -> np.ndarray:
    n = sitz.n
    return np.maximum(werte[:n], 0.0) + np.maximum(werte[n: 2 * n], 0.0)


def mischung(sitz: Sitz, c, a: float, br_wert: float, gg_ertrag: float):
    """Mischung mit fester Münze a: Anteil a beste Antwort, sonst das gegen den Gegner beste Gleichgewicht. Beide Enden sind nicht
    eindeutig; ein LP über beide nimmt das am wenigsten ausnutzbare Paar.

    br_wert = Ertrag der besten Antwort gegen c, gg_ertrag = Ertrag des besten Gleichgewichts gegen c.
    Rückgabe (Realisierungsplan der Mischung, Ausnutzbarkeit)."""
    A_ub, b_ub, A_eq, b_eq, grenzen = _mischteil(sitz, c, br_wert, a)
    n = sitz.n
    zeile = np.zeros(A_ub.shape[1])                      # das Gleichgewicht verdient wie das beste: c y0 >= (1 - a) gg
    zeile[n: 2 * n] = -c
    zeile[-1] = -(gg_ertrag - EPS)
    ziel = np.zeros(A_ub.shape[1])
    ziel[2 * n + sitz.r] = -1.0
    res = _linprog(ziel, np.vstack([A_ub, zeile]), np.append(b_ub, -(gg_ertrag - EPS)), A_eq, b_eq, grenzen)
    x = _realisierungsplan(sitz, res.x)
    return x, sitz.ausnutzbarkeit(x)


def mischung_gleicher_gewinn(sitze, ertraege, br_werte, basis, ziel: float):
    """Die günstigste Mischung aus Gleichgewicht und bester Antwort, die beide Sitze zusammen im Mittel mindestens `ziel` Mehrgewinn holen
    lässt: je Sitz beliebiges Gleichgewicht, beliebige beste Antwort und eine eigene Münze (ein LP über beide Sitze).

    Rückgabe (Ausnutzbarkeit, [x0, x1]). `br_werte[p]` ist der Ertrag der besten Antwort, `basis[p]` der des besten Gleichgewichts."""
    teile = [_mischteil(s, c, br, None) for s, c, br in zip(sitze, ertraege, br_werte)]
    breiten = [t[0].shape[1] for t in teile]
    versatz = [0, breiten[0]]
    A_ub = np.zeros((sum(t[0].shape[0] for t in teile) + 1, sum(breiten)))
    A_eq = np.zeros((sum(t[2].shape[0] for t in teile), sum(breiten)))
    zeile_ub, zeile_eq = 0, 0
    for (ub, _, eq, _, _), spalte in zip(teile, versatz):
        A_ub[zeile_ub: zeile_ub + ub.shape[0], spalte: spalte + ub.shape[1]] = ub
        A_eq[zeile_eq: zeile_eq + eq.shape[0], spalte: spalte + eq.shape[1]] = eq
        zeile_ub, zeile_eq = zeile_ub + ub.shape[0], zeile_eq + eq.shape[0]
    b_ub = np.concatenate([teile[0][1], teile[1][1], [-(ziel + (basis[0] + basis[1]) / 2 - EPS)]])
    b_eq = np.concatenate([teile[0][3], teile[1][3]])
    zielvektor = np.zeros(sum(breiten))
    for s, c, spalte in zip(sitze, ertraege, versatz):   # -(c0 x0 + c1 x1)/2 <= -(ziel + (basis0 + basis1)/2)
        A_ub[-1, spalte: spalte + s.n] = -c / 2
        A_ub[-1, spalte + s.n: spalte + 2 * s.n] = -c / 2
        zielvektor[spalte + 2 * s.n + s.r] = -0.5
    res = _linprog(zielvektor, A_ub, b_ub, A_eq, b_eq, teile[0][4] + teile[1][4])
    xs = [_realisierungsplan(s, res.x[spalte:]) for s, spalte in zip(sitze, versatz)]
    return float(np.mean([s.ausnutzbarkeit(x) for s, x in zip(sitze, xs)])), xs
