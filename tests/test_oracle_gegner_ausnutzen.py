"""Orakel: unabhängige Rechenwege für die linearen Programme.

1. Kuhn-Poker: die beschränkte Antwort auf der Normalform (alle 64 reinen Strategien je Seite aufgezählt, direkt an den Spielregeln ausgezahlt, gleiche Zeilen und
   Spalten zusammengefasst), mit zweistufigem LP (HiGHS) gegen die Sequenzform der Demo; ein Fall zusätzlich in exakten Brüchen mit dem Bruch-Simplex.
2. Leduc: das LP des Gegners mit unteren Schranken y >= a*y_fix auf seinem Realisierungsplan (die Fassung, die Johanson, Zinkevich und Bowling 2007 nennen) liefert denselben
   Zielwert wie die Fassung der Demo mit dem Dual der besten Antwort.
3. Ausnutzbarkeit und Ertrag über den Baum (beste Antwort, Profilwert) gegen die LP-Größen.
4. Störung der Auszahlungen um 1e-12: die Werte bleiben gleich."""

import itertools
from fractions import Fraction as Fr

import numpy as np
import pytest
from scipy import optimize

import gan_antwort as AW
import gan_messung as M
from gan_exact import lp_max
from gan_games import Kuhn
from gan_gegner import strategie
from gan_rng import SplitMix64
from gan_seqform import SeqForm, behavior_to_realization
from gan_tree import build

KINDS = ("erhoeher", "mitgeher", "zufall")


# --- Normalform von Kuhn (eigene Aufzählung) -------------------------------------------------------------------------------------


def _infosets(T, p):
    return [tuple(T.ilist[p][i]) for i in range(T.ninfo[p])]


def _normalform(game, T, p):
    """Matrix aus Sicht von p: Zeilen = reine Strategien von p, Spalten = reine Strategien des Gegners; Auszahlung über alle Kartenpaare direkt aus den Regeln."""
    mine = _infosets(T, p)
    other = _infosets(T, 1 - p)
    rows = [dict(zip(mine, c)) for c in itertools.product("pb", repeat=len(mine))]
    cols = [dict(zip(other, c)) for c in itertools.product("pb", repeat=len(other))]
    deals = game.chance(game.root())
    out = []
    for s in rows:
        row = []
        for t in cols:
            total = Fr(0)
            for _, pr, state in deals:
                while game.kind(state) == "p":
                    who = game.player(state)
                    key = game.infokey(state, who)
                    action = s[key] if who == p else t[key]
                    state = game.child(state, action)
                pay = game.payoff0(state)
                total += pr * (pay if p == 0 else -pay)
            row.append(total)
        out.append(row)
    return out, cols


def _opponent_mix(game, T, p, kind, cols):
    """Gemischte Strategie des Gegners über seine reinen Strategien (Produkt über die Informationsmengen, in exakten Brüchen)."""
    q = 1 - p
    zeilen = strategie(T, q, kind)
    keys = _infosets(T, q)
    mix = []
    for col in cols:
        w = Fr(1)
        for i, key in enumerate(keys):
            acts = list(T.iacts[q][i])
            w *= Fr(zeilen[i][acts.index(col[key])]).limit_denominator(1000)
        mix.append(w)
    assert sum(mix) == 1
    return mix


def _ohne_doppelte(P, y):
    """Reine Strategien, die dasselbe auszahlen (sie unterscheiden sich nur in nie erreichten Lagen), zählen einmal; ihre Gegnergewichte werden addiert."""
    zeilen = list(dict.fromkeys(tuple(r) for r in P))
    spalten: dict = {}
    for j in range(len(y)):
        key = tuple(z[j] for z in zeilen)
        spalten[key] = spalten.get(key, Fr(0)) + y[j]
    return [list(r) for r in zip(*spalten.keys())], list(spalten.values())


def _float_restricted(P, y, a):
    """Wie _exact_restricted in Gleitkomma (HiGHS), auf derselben Normalform."""
    A = np.array([[float(v) for v in r] for r in P])
    m, n = A.shape
    c = A @ np.array([float(v) for v in y])
    a_ub = np.hstack([-A.T, np.ones((n, 1))])
    a_eq = np.hstack([np.ones((1, m)), np.zeros((1, 1))])
    bounds = [(0, None)] * m + [(None, None)]

    def loese(obj, rows, rhs):
        res = optimize.linprog(-obj, A_ub=np.vstack([a_ub] + rows) if rows else a_ub, b_ub=np.concatenate([np.zeros(n), rhs]),
                               A_eq=a_eq, b_eq=[1.0], bounds=bounds, method="highs")
        assert res.status == 0, res.message
        return res

    obj = np.concatenate([a * c, [1 - a]])
    best = -loese(obj, [], []).fun
    second = np.concatenate([c, [0.0]]) if a == 0 else np.concatenate([np.zeros(m), [1.0]])
    z = loese(second, [-obj], [-(best - 1e-10)]).x[:m]
    return float(c @ z), float(np.min(A.T @ z))


def _exact_restricted(P, y, a):
    """(Ertrag gegen den Gegner, kleinster Ertrag gegen die beste Antwort) der beschränkten Antwort, exakt und mit der zweiten Stufe (größtes Minimum; bei a = 0 größter Ertrag)."""
    m, n = len(P), len(P[0])
    c = [sum(P[i][j] * y[j] for j in range(n)) for i in range(m)]
    a_ub = [[-P[i][j] for i in range(m)] + [Fr(1), Fr(-1)] for j in range(n)]
    b_ub = [Fr(0)] * n
    a_eq = [[Fr(1)] * m + [Fr(0), Fr(0)]]
    b_eq = [Fr(1)]
    obj = [a * ci for ci in c] + [(1 - a), -(1 - a)]
    best, _ = lp_max(obj, a_ub, b_ub, a_eq, b_eq)
    second = c + [Fr(0), Fr(0)] if a == 0 else [Fr(0)] * m + [Fr(1), Fr(-1)]
    _, z = lp_max(second, a_ub + [[-o for o in obj]], b_ub + [-best], a_eq, b_eq)
    z = z[:m]
    gain = sum(c[i] * z[i] for i in range(m))
    low = min(sum(P[i][j] * z[i] for i in range(m)) for j in range(n))
    return gain, low


@pytest.fixture(scope="module")
def kuhn():
    game = Kuhn(3)
    T = build(game)
    return game, T, SeqForm(T)


@pytest.mark.parametrize("kind", KINDS)
def test_kuhn_restricted_response_matches_the_enumerated_normal_form(kuhn, kind):
    game, T, sf = kuhn
    for p in (0, 1):
        voll, cols = _normalform(game, T, p)
        P, y = _ohne_doppelte(voll, _opponent_mix(game, T, p, kind, cols))
        assert len(P) == (27 if p == 0 else 64)
        sitz = AW.Sitz(sf, p)
        q = 1 - p
        prof = [None, None]
        prof[q] = strategie(T, q, kind)
        c = sitz.M @ np.array(behavior_to_realization(sf, prof[q], q), dtype=float)
        for a in (0.0, 0.25, 0.5, 0.75, 1.0):
            gain, low = _float_restricted(P, y, a)
            x = sitz.beschraenkt(c, a)
            assert c @ x == pytest.approx(gain, abs=1e-7), (kind, p, a)
            assert sitz.min_ertrag(x) == pytest.approx(low, abs=1e-7), (kind, p, a)


def test_kuhn_one_case_in_exact_fractions(kuhn):
    """Gegner „erhöht immer“, zweiter Sitz, a = 1/4: Bruch-Simplex ohne jede Rundung gegen die Sequenzform."""
    game, T, sf = kuhn
    voll, cols = _normalform(game, T, 1)
    P, y = _ohne_doppelte(voll, _opponent_mix(game, T, 1, "erhoeher", cols))
    gain, low = _exact_restricted(P, y, Fr(1, 4))
    assert (gain, low) == (Fr(1, 9), Fr(1, 18))
    sitz = AW.Sitz(sf, 1)
    prof = [strategie(T, 0, "erhoeher"), None]
    c = sitz.M @ np.array(behavior_to_realization(sf, prof[0], 0), dtype=float)
    x = sitz.beschraenkt(c, 0.25)
    assert c @ x == pytest.approx(float(gain), abs=1e-9) and sitz.min_ertrag(x) == pytest.approx(float(low), abs=1e-9)


def test_kuhn_game_value_is_minus_one_eighteenth(kuhn):
    _, _, sf = kuhn
    assert AW.Sitz(sf, 0).spielwert() == pytest.approx(-1 / 18, abs=1e-9)
    assert AW.Sitz(sf, 1).spielwert() == pytest.approx(1 / 18, abs=1e-9)


# --- Leduc: das LP des Gegners mit unteren Schranken ------------------------------------------------------------------------------


def _restricted_game_value(sitz, y_fix, a):
    """min_{y} max_x x^T M y mit y >= a*y_fix und F y = f (Gegnerseite): Variablen y und die Dualvariablen w der besten Antwort von Sitz p (E^T w >= M y)."""
    k = sitz.E.shape[0]
    obj = np.concatenate([np.zeros(sitz.m), np.eye(k)[0]])
    a_ub = np.hstack([sitz.M, -sitz.E.T])
    a_eq = np.hstack([sitz.F, np.zeros((sitz.F.shape[0], k))])
    b_eq = np.zeros(sitz.F.shape[0])
    b_eq[0] = 1
    bounds = [(a * y_fix[j], None) for j in range(sitz.m)] + [(None, None)] * k
    res = optimize.linprog(obj, A_ub=a_ub, b_ub=np.zeros(sitz.n), A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
    assert res.status == 0, res.message
    return res.fun


@pytest.mark.parametrize("kind", KINDS)
def test_leduc_restricted_value_matches_the_opponent_side_program(spiel, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    for p, sitz in enumerate(spiel.sitze):
        for a in (0.25, 0.5, 0.9):
            stage1 = sitz.maximiere(a * g.c[p], 1 - a).wert
            assert stage1 == pytest.approx(_restricted_game_value(sitz, g.y[p], a), abs=1e-7), (kind, p, a)


# --- Ertrag und Ausnutzbarkeit über den Baum gegen die LP-Größen ------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_tree_evaluation_agrees_with_the_program(spiel, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    for a in (0.0, 0.25, 0.5, 1.0):
        xs = M.rnr(g, a)
        gain, gap = M.kennzahlen(g, xs)
        lp_gain = np.mean([g.c[p] @ xs[p] - g.gg[p] for p in (0, 1)])
        lp_gap = np.mean([s.spielwert() - s.min_ertrag(x) for s, x in zip(spiel.sitze, xs)])
        assert gain == pytest.approx(lp_gain, abs=1e-7)
        assert gap == pytest.approx(lp_gap, abs=1e-7)


# --- Störung der Auszahlungen ----------------------------------------------------------------------------------------------------


class _Stoer(AW.Sitz):
    def __init__(self, sitz, rng):
        self.__dict__.update(sitz.__dict__)
        self.M = sitz.M + np.where(sitz.M != 0, (np.array([[rng.uniform() for _ in range(sitz.m)] for _ in range(sitz.n)]) - 0.5) * 2e-12, 0.0)
        self._wert = None


@pytest.mark.parametrize("kind", KINDS)
def test_results_survive_a_perturbation_of_the_payoffs_by_1e_minus_12(spiel, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    rng = SplitMix64(35)
    for p, sitz in enumerate(spiel.sitze):
        other = _Stoer(sitz, rng)
        c = other.M @ g.y[p]
        for a in (0.25, 0.5, 1.0):
            x, x2 = sitz.beschraenkt(g.c[p], a), other.beschraenkt(c, a)
            assert c @ x2 == pytest.approx(g.c[p] @ x, abs=1e-6), (kind, p, a)
            assert other.min_ertrag(x2) == pytest.approx(sitz.min_ertrag(x), abs=1e-6), (kind, p, a)
        _, e = AW.mischung(sitz, g.c[p], 0.25, g.br[p], g.gg[p])
        _, e2 = AW.mischung(other, c, 0.25, g.br[p], g.gg[p])
        assert e2 == pytest.approx(e, abs=1e-6), (kind, p)
    others = [_Stoer(sitz, rng) for sitz in spiel.sitze]
    cs = [o.M @ g.y[p] for p, o in enumerate(others)]
    e = AW.mischung_gleicher_gewinn(spiel.sitze, g.c, g.br, g.gg, 0.5 * g.voll)[0]
    e2 = AW.mischung_gleicher_gewinn(others, cs, g.br, g.gg, 0.5 * g.voll)[0]
    assert e2 == pytest.approx(e, abs=1e-6), kind
