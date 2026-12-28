"""Kern: Gegner, LP-Antworten und Eigenschaften der Grenzkurve und der Mischung."""

import numpy as np
import pytest

import gan_antwort as AW
import gan_constants as C
import gan_messung as M
from gan_gegner import strategie
from gan_visualization import linien

KINDS = ("erhoeher", "mitgeher", "zufall")


def _acts(T, q, i):
    return T.iacts[q][i]


@pytest.mark.parametrize("kind", KINDS)
def test_opponent_strategy_is_a_distribution_with_the_named_habit(spiel, kind):
    T = spiel.T
    for q in (0, 1):
        rows = strategie(T, q, kind)
        assert len(rows) == T.ninfo[q] == 144
        for i, row in enumerate(rows):
            assert sum(row) == pytest.approx(1.0)
            acts = _acts(T, q, i)
            if kind == "erhoeher":
                assert row[acts.index("r" if "r" in acts else "c")] == 1.0
            elif kind == "mitgeher":
                assert row[acts.index("c")] == 1.0
            else:
                assert row == pytest.approx([1 / len(acts)] * len(acts))


@pytest.mark.parametrize("kind", KINDS)
def test_opponent_plan_fulfils_the_sequence_constraints(spiel, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    for p, sitz in enumerate(spiel.sitze):
        y = g.y[p]
        assert (y >= 0).all()
        assert sitz.F @ y == pytest.approx(np.eye(sitz.r)[0], abs=1e-12)


def test_tree_size_and_game_value(spiel):
    assert spiel.T.n == 1939 and spiel.sf.n == [337, 337]
    assert spiel.sitze[0].spielwert() == pytest.approx(-0.0856064, abs=1e-6)
    assert spiel.sitze[1].spielwert() == pytest.approx(0.0856064, abs=1e-6)


@pytest.mark.parametrize("kind", KINDS)
def test_confidence_zero_is_an_equilibrium_with_no_gain(lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    gain, gap = M.kennzahlen(g, M.rnr(g, 0.0))
    assert gain == pytest.approx(0.0, abs=1e-7) and gap == pytest.approx(0.0, abs=1e-7)


@pytest.mark.parametrize("kind", KINDS)
def test_full_confidence_is_the_least_exploitable_best_response(spiel, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    gain, gap = M.kennzahlen(g, M.rnr(g, 1.0))
    assert gain == pytest.approx(g.voll, abs=1e-7)
    # eine reine beste Antwort aus dem Baum holt denselben Ertrag, ist aber nie weniger ausnutzbar
    assert M.baum_beste_antwort(g) >= gap - 1e-7
    for p, sitz in enumerate(spiel.sitze):
        assert g.br[p] == pytest.approx(max(g.c[p] @ g.x_br[p], g.c[p] @ g.x_gg[p]), abs=1e-7)


@pytest.mark.parametrize("kind", KINDS)
def test_gain_and_exploitability_grow_with_confidence(tab, kind):
    stufen = tab["gegner"][kind]["stufen"]
    werte = [stufen[f"{a:.2f}"]["rnr"] for a in C.A_STUFEN]
    for (g1, e1), (g2, e2) in zip(werte, werte[1:]):
        assert g2 >= g1 - 1e-6 and e2 >= e1 - 1e-6


@pytest.mark.parametrize("kind", KINDS)
def test_frontier_is_monotone_and_convex(tab, kind):
    front = tab["gegner"][kind]["front"]
    gain = np.array([g for g, _ in front])
    gap = np.array([e for _, e in front])
    assert np.diff(gain) == pytest.approx(gain[-1] / C.FRONT_PUNKTE, abs=1e-6)
    assert (np.diff(gap) >= -1e-6).all() and (np.diff(gap, 2) >= -1e-5).all()


@pytest.mark.parametrize("kind", KINDS)
def test_every_mixture_in_the_table_is_at_least_as_exploitable_as_the_frontier(tab, lagen_je_gegner, kind):
    stufen = tab["gegner"][kind]["stufen"]
    for a in C.A_STUFEN:
        s = stufen[f"{a:.2f}"]
        assert s["mix_gleich"] >= s["rnr"][1] - 1e-5, (kind, a)
    g = lagen_je_gegner[kind]
    misch = tab["gegner"][kind]["mischkurve"]
    for k in (4, 14, 26, 36):
        gain, gap = misch[k]
        assert gap >= M.grenze(g, gain)[0] - 1e-6, (kind, k)


@pytest.mark.parametrize("kind", KINDS)
def test_mixture_gain_is_linear_and_its_exploitability_at_most_linear(lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    top = M.kennzahlen(g, M.rnr(g, 1.0))[1]
    for a in (0.25, 0.6):
        gain, gap, xs = M.mischen(g, a)
        assert gain == pytest.approx(a * g.voll, abs=1e-6)
        assert gap <= a * top + 1e-6
        assert M.kennzahlen(g, xs) == pytest.approx((gain, gap), abs=1e-6)


@pytest.mark.parametrize("kind", KINDS)
def test_frontier_point_at_a_restricted_response_gain_has_the_same_exploitability(lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    for a in (0.25, 0.75):
        gain, gap = M.kennzahlen(g, M.rnr(g, a))
        assert M.grenze(g, gain)[0] == pytest.approx(gap, abs=1e-5), (kind, a)


def test_ambiguous_confidence_step_offers_a_second_optimum(spiel, lagen_je_gegner):
    g = lagen_je_gegner["erhoeher"]
    a = 0.5
    x = M.rnr(g, a)
    other = [s.beschraenkt_anderes_ende(g.c[p], a) for p, s in enumerate(spiel.sitze)]
    obj = lambda xs: [a * g.c[p] @ xs[p] + (1 - a) * spiel.sitze[p].min_ertrag(xs[p]) for p in (0, 1)]
    assert obj(x) == pytest.approx(obj(other), abs=1e-6)                     # gleich gut
    assert M.kennzahlen(g, other)[1] > M.kennzahlen(g, x)[1] + 0.05          # aber ausnutzbarer


def test_worst_case_at_the_slider_maximum_runs(lagen_je_gegner):
    g = lagen_je_gegner["zufall"]
    gain, gap = M.kennzahlen(g, M.rnr(g, 0.95))
    assert 0 < gain <= g.voll + 1e-9 and gap > 0


# --- Die günstigste Mischung ---------------------------------------------------------------------------------------------------------


def _kandidaten(spiel, g, p):
    """Verschiedene Gleichgewichte und verschiedene beste Antworten von Sitz p, um die Mischungen zu bilden."""
    sitz, c = spiel.sitze[p], g.c[p]
    ist_gg = [(np.zeros(sitz.n), 1.0, sitz.spielwert() - C.SPALTEN_EPS)]
    ist_br = [(c, 0.0, g.br[p] - C.SPALTEN_EPS)]
    rng = np.random.default_rng(35 + p)
    zufall = [rng.random(sitz.n) - 0.5 for _ in range(2)]
    gleichgewichte = [g.x_gg[p], sitz.schlechtestes_gleichgewicht(c)] + [sitz.maximiere(z, 0.0, ist_gg).x for z in zufall]
    antworten = [g.x_br[p]] + [sitz.maximiere(z, 0.0, ist_br).x for z in zufall]
    return gleichgewichte, antworten


@pytest.mark.parametrize("kind", KINDS)
def test_no_checked_mixture_is_less_exploitable_than_the_cheapest_one(spiel, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    teile = [_kandidaten(spiel, g, p) for p in (0, 1)]
    for anteil in (0.25, 0.5, 0.8):
        ziel = anteil * g.voll
        billigste = M.mischen_gleich(g, ziel)[1]
        assert billigste <= M.mischen(g, anteil)[1] + 1e-6                       # dieselbe Münze an beiden Sitzen
        je_sitz = []                                                            # je Sitz: (Gleichgewicht, beste Antwort)
        for p in (0, 1):
            je_sitz.append([(x0, x1) for x0 in teile[p][0] for x1 in teile[p][1]])
        geprueft = 0
        for x00, x01 in je_sitz[0]:
            for a0 in np.linspace(0, 1, 11):
                x0 = a0 * x01 + (1 - a0) * x00
                gewinn0 = g.c[0] @ x0 - g.gg[0]
                e0 = spiel.sitze[0].ausnutzbarkeit(x0)
                for x10, x11 in je_sitz[1][::5]:
                    unten, oben = g.c[1] @ x10 - g.gg[1], g.c[1] @ x11 - g.gg[1]
                    a1 = (2 * ziel - gewinn0 - unten) / (oben - unten)          # Münze von Sitz 1, damit das Mittel `ziel` ist
                    if not 0 <= a1 <= 1:
                        continue
                    x1 = a1 * x11 + (1 - a1) * x10
                    assert (e0 + spiel.sitze[1].ausnutzbarkeit(x1)) / 2 >= billigste - 1e-6, (kind, anteil, a0, a1)
                    geprueft += 1
        assert geprueft > 50, (kind, anteil, geprueft)


@pytest.mark.parametrize("kind", KINDS)
def test_the_cheapest_mixture_really_is_a_mixture_with_the_wanted_gain(spiel, lagen_je_gegner, kind, monkeypatch):
    """Die Lösung zerfällt je Sitz in Münze a, eine beste Antwort und ein Gleichgewicht; Gewinn und Ausnutzbarkeit stimmen über den Baum."""
    g = lagen_je_gegner[kind]
    loesungen = []
    echt = AW._linprog
    monkeypatch.setattr(AW, "_linprog", lambda *args: loesungen.append(echt(*args)) or loesungen[-1])
    ziel = 0.5 * g.voll
    gewinn, ausnutz, xs = M.mischen_gleich(g, ziel)
    z, versatz = loesungen[-1].x, 0
    for p, sitz in enumerate(spiel.sitze):
        n, r = sitz.n, sitz.r
        y1, y0, a = z[versatz: versatz + n], z[versatz + n: versatz + 2 * n], z[versatz + 2 * n + 2 * r]
        versatz += 2 * n + 2 * r + 1
        assert -1e-9 <= a <= 1 + 1e-9                                            # die Münze darf an einem Sitz 0 oder 1 sein
        if a > 1e-6:
            assert g.c[p] @ (y1 / a) == pytest.approx(g.br[p], abs=1e-6)         # beste Antwort
        if a < 1 - 1e-6:
            assert sitz.ausnutzbarkeit(y0 / (1 - a)) == pytest.approx(0.0, abs=1e-6)  # Gleichgewicht
        assert xs[p] == pytest.approx(y1 + y0, abs=1e-9)
    assert gewinn >= ziel - 1e-6
    assert M.kennzahlen(g, xs) == pytest.approx((gewinn, ausnutz), abs=1e-6)


@pytest.mark.parametrize("kind", KINDS)
def test_every_slider_point_lies_on_the_drawn_lines(tab, kind):
    """Die Raute liegt auf der grünen Linie, die gepunktete Strecke endet auf der orangen; beide Linien fallen nicht zurück."""
    eintrag = tab["gegner"][kind]
    front, misch = linien(eintrag)
    for a in C.A_STUFEN:
        s = eintrag["stufen"][f"{a:.2f}"]
        assert list(s["rnr"]) in front and [s["rnr"][0], s["mix_gleich"]] in misch, a
    for linie in (front, misch):
        assert (np.diff([x for _, x in linie]) >= -1e-5).all()
