"""Alle Messungen des Stücks. tools/make_grid.py rechnet sie vor und schreibt data/tables.json; die App liest nur die Tabelle, und die
Tests rechnen Stichproben mit denselben Funktionen neu.

Maße in Chips je Hand, Mittel beider Sitze:
  Mehrgewinn    Ertrag gegen den schwachen Gegner minus Ertrag des gegen ihn besten Gleichgewichts
  Ausnutzbarkeit  was die beste Antwort eines beliebigen Gegners über den Spielwert hinaus gewinnt"""

import hashlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import gan_antwort as AW
import gan_constants as C
from gan_games import Leduc
from gan_gegner import strategie
from gan_seqform import SeqForm, behavior_to_realization, realization_to_behavior
from gan_strategy import best_response, profile_value, reach_of_others
from gan_tree import build

QUELLEN = ("gan_games.py", "gan_tree.py", "gan_strategy.py", "gan_seqform.py", "gan_gegner.py", "gan_antwort.py", "gan_messung.py")


def parameter() -> dict:
    """Die Konstanten, von denen die Tabelle abhängt (sie steht in der Tabelle selbst; Texte in gan_constants dürfen sich ändern)."""
    return {"a_stufen": list(C.A_STUFEN), "front_punkte": C.FRONT_PUNKTE, "eps": C.SPALTEN_EPS, "lagen_je_sitz": C.LAGEN_JE_SITZ,
            "lagen_min_weg": C.LAGEN_MIN_WEG, "lagen_min_unterschied": C.LAGEN_MIN_UNTERSCHIED}


def erzeuger_hash() -> str:
    """Prüfsumme der Quelldateien, aus denen data/tables.json entsteht (Zeilenenden vereinheitlicht)."""
    ordner = Path(__file__).resolve().parent
    h = hashlib.sha256()
    for name in QUELLEN:
        h.update((ordner / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


@dataclass(frozen=True)
class Spiel:
    T: object
    sf: SeqForm
    sitze: tuple


@lru_cache(maxsize=1)
def spiel() -> Spiel:
    T = build(Leduc())
    sf = SeqForm(T)
    return Spiel(T, sf, (AW.Sitz(sf, 0), AW.Sitz(sf, 1)))


def tausch(wert_fuer_spieler_0: float, p: int) -> float:
    return wert_fuer_spieler_0 if p == 0 else -wert_fuer_spieler_0


@dataclass(frozen=True)
class Gegnerlage:
    """Alles, was vom Gegner abhängt, je Sitz p (Liste der Länge 2)."""
    art: str
    st: tuple          # Verhaltensstrategie des Gegners (Platz 1 - p) als Profil
    y: tuple           # sein Realisierungsplan
    c: tuple           # Ertrag je eigener Sequenz gegen ihn
    x_gg: tuple        # bestes Gleichgewicht gegen ihn
    x_br: tuple        # am wenigsten ausnutzbare beste Antwort
    gg: tuple          # Ertrag des besten Gleichgewichts
    br: tuple          # Ertrag der besten Antwort

    @property
    def voll(self) -> float:
        """Voller Mehrgewinn (Mittel beider Sitze)."""
        return float(np.mean([b - g for b, g in zip(self.br, self.gg)]))


@lru_cache(maxsize=3)
def gegnerlage(art: str) -> Gegnerlage:
    s = spiel()
    stl, ys, cs, xgs, xbs, ggs, brs = [], [], [], [], [], [], []
    for p, sitz in enumerate(s.sitze):
        q = 1 - p
        zeilen = strategie(s.T, q, art)
        profil = [None, None]
        profil[q] = zeilen
        profil[p] = [[1.0 / n] * n for n in s.T.nact[p]]
        y = np.array(behavior_to_realization(s.sf, profil[q], q), dtype=float)
        c = sitz.M @ y
        xg = sitz.beschraenkt(c, 0.0)
        xb = sitz.beschraenkt(c, 1.0)
        stl.append(profil)
        ys.append(y)
        cs.append(c)
        xgs.append(xg)
        xbs.append(xb)
        ggs.append(float(c @ xg))
        brs.append(float(c @ xb))
    return Gegnerlage(art, tuple(stl), tuple(ys), tuple(cs), tuple(xgs), tuple(xbs), tuple(ggs), tuple(brs))


def verhalten(s: Spiel, x, p: int):
    return realization_to_behavior(s.sf, x, p)


def profil(g: Gegnerlage, s: Spiel, x, p: int):
    st = [None, None]
    st[p] = verhalten(s, x, p)
    st[1 - p] = g.st[p][1 - p]
    return st


def kennzahlen(g: Gegnerlage, xs) -> tuple[float, float]:
    """(Mehrgewinn, Ausnutzbarkeit) zweier Realisierungspläne [x0, x1], Mittel beider Sitze. Beides über den Baum nachgerechnet,
    nicht über das LP: Ertrag mit profile_value, Ausnutzbarkeit über die beste Antwort (gan_strategy.best_response)."""
    s = spiel()
    gewinn, ausnutz = [], []
    for p, x in enumerate(xs):
        st = profil(g, s, x, p)
        gewinn.append(tausch(profile_value(s.T, st), p) - g.gg[p])
        br, _ = best_response(s.T, st, 1 - p)
        ausnutz.append(br + s.sitze[p].spielwert())       # Wert des anderen = -v_p; br - (-v_p)
    return float(np.mean(gewinn)), float(np.mean(ausnutz))


def rnr(g: Gegnerlage, a: float):
    s = spiel()
    if a <= 0:
        return list(g.x_gg)
    if a >= 1:
        return list(g.x_br)
    return [sitz.beschraenkt(g.c[p], a) for p, sitz in enumerate(s.sitze)]


def mischen(g: Gegnerlage, a: float):
    """(Mehrgewinn, Ausnutzbarkeit, [x0, x1]) der Mischung mit derselben Münze a an beiden Sitzen: Anteil a beste Antwort, sonst das gegen
    den Gegner beste Gleichgewicht; unter allen solchen Paaren das am wenigsten ausnutzbare."""
    s = spiel()
    xs, ausnutz = [], []
    for p, sitz in enumerate(s.sitze):
        if a <= 0:
            x = g.x_gg[p]
            e = sitz.ausnutzbarkeit(x)
        elif a >= 1:
            x = g.x_br[p]
            e = sitz.ausnutzbarkeit(x)
        else:
            x, e = AW.mischung(sitz, g.c[p], a, g.br[p], g.gg[p])
        xs.append(x)
        ausnutz.append(e)
    gewinn = float(np.mean([g.c[p] @ xs[p] - g.gg[p] for p in (0, 1)]))
    return gewinn, float(np.mean(ausnutz)), xs


def mischen_gleich(g: Gegnerlage, ziel: float):
    """(Mehrgewinn, Ausnutzbarkeit, [x0, x1]) der günstigsten Mischung mit mindestens dem Mehrgewinn `ziel`: je Sitz beliebiges
    Gleichgewicht, beliebige beste Antwort und eigene Münze."""
    s = spiel()
    if ziel <= 0:
        return mischen(g, 0.0)
    if ziel >= g.voll - 1e-9:
        return mischen(g, 1.0)
    ausnutz, xs = AW.mischung_gleicher_gewinn(s.sitze, g.c, g.br, g.gg, ziel)
    gewinn = float(np.mean([g.c[p] @ xs[p] - g.gg[p] for p in (0, 1)]))
    return gewinn, ausnutz, xs


def grenze(g: Gegnerlage, ziel: float):
    """Kleinste mittlere Ausnutzbarkeit für den Mehrgewinn `ziel` (Grenzkurve): (Ausnutzbarkeit, [x0, x1])."""
    s = spiel()
    return AW.grenzpunkt(s.sitze, g.c, g.gg, ziel)


def baum_beste_antwort(g: Gegnerlage):
    """Eine reine beste Antwort aus dem Baumdurchlauf (bei Gleichstand der erste Zug): Ertrag wie die beste, Ausnutzbarkeit je nach Wahl."""
    s = spiel()
    ausnutz = []
    for p, sitz in enumerate(s.sitze):
        _, wahl = best_response(s.T, g.st[p], p)
        st = [None, None]
        st[p] = [[1.0 if a == wahl[i] else 0.0 for a in range(s.T.nact[p][i])] for i in range(s.T.ninfo[p])]
        st[1 - p] = g.st[p][1 - p]
        br, _ = best_response(s.T, st, 1 - p)
        ausnutz.append(br + sitz.spielwert())
    return float(np.mean(ausnutz))


def messe_gegner(art: str) -> dict:
    """Die Tabelle eines Gegners (ohne die Lagen der Ansicht 2, siehe messe_lagen)."""
    s = spiel()
    g = gegnerlage(art)
    voll = g.voll
    stufen = {}
    for a in C.A_STUFEN:
        xs = rnr(g, a)
        gewinn, ausnutz = kennzahlen(g, xs)
        eintrag = {"rnr": [gewinn, ausnutz]}
        mg, me, _ = mischen(g, a)
        eintrag["mix"] = [mg, me]
        eintrag["mix_gleich"] = mischen_gleich(g, min(max(gewinn, 0.0), voll))[1]
        if 0 < a < 1:
            anderes = [sitz.beschraenkt_anderes_ende(g.c[p], a) for p, sitz in enumerate(s.sitze)]
            eintrag["rnr_ende"] = list(kennzahlen(g, anderes))
        stufen[f"{a:.2f}"] = eintrag
    front = []
    misch = []
    for k in range(C.FRONT_PUNKTE + 1):
        ziel = voll * k / C.FRONT_PUNKTE
        ausnutz = 0.0 if k == 0 else grenze(g, ziel)[0]
        front.append([ziel, ausnutz])
        misch.append([ziel, mischen_gleich(g, ziel)[1]])
    schlechteste = [sitz.schlechtestes_gleichgewicht(g.c[p]) for p, sitz in enumerate(s.sitze)]
    return {
        "gg_ertrag": float(np.mean(g.gg)),
        "gg_schlechtestes": float(np.mean([g.c[p] @ schlechteste[p] for p in (0, 1)])),
        "br_ertrag": float(np.mean(g.br)),
        "voll": voll,
        "br_baum_ausnutzbarkeit": baum_beste_antwort(g),
        "stufen": stufen,
        "front": front,
        "mischkurve": misch,
    }


# --- Lagen für Ansicht 2 ------------------------------------------------------------------------------------------------------------


def _flaeche(sitz, ziel_x, ziel_q0, schwellen):
    """Bedingungen 'liegt in der Menge der optimalen Lösungen' als Zeilen für Sitz.maximiere."""
    erste = sitz.maximiere(ziel_x, ziel_q0, schwellen)
    return list(schwellen) + [(ziel_x, ziel_q0, erste.wert - C.SPALTEN_EPS)]


def flaechen(g: Gegnerlage, p: int, a: float):
    """(Fläche des Gleichgewichts, Fläche der beschränkten Antwort) von Sitz p als Schwellen-Zeilen: alle optimalen Lösungen."""
    sitz = spiel().sitze[p]
    nichts = np.zeros(sitz.n)
    gg_wert = [(nichts, 1.0, sitz.spielwert() - C.SPALTEN_EPS)]
    gg = _flaeche(sitz, g.c[p], 0.0, gg_wert)
    if a >= 1:
        rnr_f = _flaeche(sitz, g.c[p], 0.0, [])
    else:
        rnr_f = _flaeche(sitz, a * g.c[p], 1.0 - a, [])
    return gg, rnr_f


def eindeutig(p: int, i: int, x, flaeche) -> list | None:
    """Die Zugwahrscheinlichkeiten in Informationsmenge i, falls sie in ALLEN Lösungen der Fläche gleich sind (und die Lage in allen
    erreichbar ist), sonst None. x ist eine Lösung aus der Fläche."""
    s = spiel()
    sitz, sf = s.sitze[p], s.sf
    eltern = sf.ipar[p][i]
    folgen = [sf.seqid[p][(i, a)] for a in range(s.T.nact[p][i])]
    if x[eltern] < 1e-6:
        return None
    vektor = np.zeros(sitz.n)
    vektor[eltern] = -1.0
    if -sitz.maximiere(vektor, 0.0, flaeche).wert < 1e-6:       # kleinster Wert von x(Eltern)
        return None
    anteile = []
    for f in folgen:
        anteil = float(x[f] / x[eltern])
        v = np.zeros(sitz.n)
        v[f] = 1.0
        v[eltern] = -anteil
        if sitz.maximiere(v, 0.0, flaeche).wert > 1e-6 or sitz.maximiere(-v, 0.0, flaeche).wert > 1e-6:
            return None
        anteile.append(min(max(anteil, 0.0), 1.0))
    return anteile


def feste_haeufigkeit(p: int, i: int, flaeche) -> bool:
    """Führt Sitz p in ALLEN Lösungen der Fläche gleich oft zur Lage i? Nur dann ist ihre Häufigkeit eine Zahl ohne Löserwahl."""
    s = spiel()
    sitz = s.sitze[p]
    vektor = np.zeros(sitz.n)
    vektor[s.sf.ipar[p][i]] = 1.0
    return sitz.maximiere(vektor, 0.0, flaeche).wert + sitz.maximiere(-vektor, 0.0, flaeche).wert < 1e-6


def gewicht_der_lage(g: Gegnerlage, p: int, x, i: int) -> float:
    """Wie oft die Lage vorkommt (Anteil der Hände), wenn Sitz p nach x spielt und der Gegner nach seiner Schwäche."""
    s = spiel()
    st = profil(g, s, x, p)
    ohne_mich = reach_of_others(s.T, st, p)                  # Zufall mal Gegner
    eltern = s.sf.ipar[p][i]
    return float(sum(ohne_mich[h] for h in s.T.inodes[p][i]) * x[eltern])


def lage_info(p: int, i: int) -> dict:
    """Schlüssel der Informationsmenge: eigene Karte, öffentliche Karte, Verlauf der Runde 1 und des aktuellen Abschnitts."""
    s = spiel()
    _, karte, offen, h1, h = s.T.ilist[p][i]
    return {"karte": karte, "offen": offen, "runde1": h1 if offen is not None else h, "runde2": h if offen is not None else None,
            "zuege": list(s.T.iacts[p][i])}


def messe_lagen(art: str, a: float) -> list[dict]:
    """Bis zu LAGEN_JE_SITZ Lagen je Sitz, in denen sich Gleichgewicht und beschränkte Antwort am stärksten unterscheiden
    (Häufigkeit mal Unterschied), nur solche, die in allen optimalen Lösungen gleich sind."""
    if a <= 0:
        return []
    s = spiel()
    g = gegnerlage(art)
    xs = rnr(g, a)
    ergebnis = []
    for p in (0, 1):
        x_gg, x_a = g.x_gg[p], xs[p]
        sig_gg = verhalten(s, x_gg, p)
        sig_a = verhalten(s, x_a, p)
        kandidaten = []
        for i in range(s.T.ninfo[p]):
            eltern = s.sf.ipar[p][i]
            if x_gg[eltern] < 1e-6 or x_a[eltern] < 1e-6:
                continue
            unterschied = 0.5 * sum(abs(u - v) for u, v in zip(sig_gg[i], sig_a[i]))
            gewicht = gewicht_der_lage(g, p, x_a, i)
            if unterschied >= C.LAGEN_MIN_UNTERSCHIED and gewicht >= C.LAGEN_MIN_WEG:
                kandidaten.append((-round(unterschied * gewicht, 8), i, gewicht))       # gerundet: Gleichstände entscheidet die Nummer, auf jeder Plattform
        if not kandidaten:
            continue
        gg_f, a_f = flaechen(g, p, a)
        gefunden = 0
        for _, i, gewicht in sorted(kandidaten):
            if gefunden >= C.LAGEN_JE_SITZ:
                break
            p_gg = eindeutig(p, i, x_gg, gg_f)
            p_a = eindeutig(p, i, x_a, a_f) if p_gg is not None else None
            if p_a is None or 0.5 * sum(abs(u - v) for u, v in zip(p_gg, p_a)) < C.LAGEN_MIN_UNTERSCHIED or not feste_haeufigkeit(p, i, a_f):
                continue
            ergebnis.append({"sitz": p, "menge": i, "gewicht": gewicht, "gg": p_gg, "antwort": p_a, **lage_info(p, i)})
            gefunden += 1
    return ergebnis
