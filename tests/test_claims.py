"""Jede Zahl aus README und App-Texten. Die Tabellenzeilen der README werden aus data/tables.json neu gebildet und müssen wörtlich dort stehen; die Sätze mit Zahlen werden
einzeln geprüft; die Tabelle wird in Stichproben neu gerechnet (Band statt bitgenau, die Plattform weicht an der letzten Stelle ab)."""

from pathlib import Path

import pytest

import gan_constants as C
import gan_evaluation as ev
import gan_messung as M
from gan_evaluation import vielfaches, zahl

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
KINDS = ("erhoeher", "mitgeher", "zufall")


def _zeile(*zellen):
    return "| " + " | ".join(zellen) + " |"


def test_table_was_generated_from_the_current_code_and_constants(tab):
    assert tab["erzeuger"] == M.erzeuger_hash(), "tools/make_grid.py neu laufen lassen"
    assert tab["parameter"] == M.parameter()


@pytest.mark.parametrize("kind", KINDS)
def test_samples_of_the_table_are_reproduced(tab, lagen_je_gegner, kind):
    g = lagen_je_gegner[kind]
    e = tab["gegner"][kind]
    assert g.voll == pytest.approx(e["voll"], abs=1e-5)
    for a in (0.25, 0.5, 0.95):
        stufe = e["stufen"][f"{a:.2f}"]
        assert M.kennzahlen(g, M.rnr(g, a)) == pytest.approx(stufe["rnr"], abs=1e-5)
        assert M.mischen(g, a)[:2] == pytest.approx(stufe["mix"], abs=1e-5)
        assert M.mischen_gleich(g, stufe["rnr"][0])[1] == pytest.approx(stufe["mix_gleich"], abs=1e-5)
    for k in (10, 20, 36):
        ziel, gap = e["front"][k]
        assert M.grenze(g, ziel)[0] == pytest.approx(gap, abs=1e-5)
        ziel, gap = e["mischkurve"][k]
        assert M.mischen_gleich(g, ziel)[1] == pytest.approx(gap, abs=1e-5)


@pytest.mark.parametrize("kind", KINDS)
def test_situations_of_the_table_are_reproduced(tab, kind):
    neu = M.messe_lagen(kind, 0.25)
    alt = tab["gegner"][kind]["lagen"]["0.25"]
    assert [(l["sitz"], l["menge"]) for l in neu] == [(l["sitz"], l["menge"]) for l in alt]
    for n, o in zip(neu, alt):
        assert n["gg"] == pytest.approx(o["gg"], abs=1e-4) and n["antwort"] == pytest.approx(o["antwort"], abs=1e-4)


def test_game_and_tree_size(spiel):
    assert "1.939 Knoten, je Sitz 144 Informationsmengen und 337 Sequenzen" in README
    assert spiel.T.n == 1939 and spiel.T.ninfo == [144, 144] and spiel.sf.n == [337, 337]
    assert "−0,0856, für den zweiten +0,0856" in README
    assert zahl(spiel.sitze[0].spielwert(), 4) == "-0,0856" and zahl(spiel.sitze[1].spielwert(), 4) == "0,0856"


def test_full_exploitation_figures(tab):
    voll = {k: ev.ansicht(k, 1.0) for k in KINDS}
    assert [zahl(voll[k].ausnutz) for k in KINDS] == ["0,51", "0,33", "3,42"]
    assert "um 0,51 (Gegner erhöht immer), 0,33 (geht immer mit) und 3,42 (spielt zufällig)" in README
    for k in KINDS:
        e = tab["gegner"][k]
        best = zahl(e["gg_ertrag"])
        row = _zeile(C.GEGNER_NAMEN[k],
                     f"{best} ({'je nach Gleichgewicht ' if k == 'erhoeher' else ''}{zahl(e['gg_schlechtestes'])} bis {best})",
                     zahl(e["br_ertrag"]), zahl(e["voll"]), zahl(voll[k].ausnutz))
        assert row in README, row


def test_confidence_table():
    zeilen = {"erhoeher": (0.25, 0.5, 0.9), "mitgeher": (0.25, 0.5, 0.9), "zufall": (0.25, 0.5, 1.0)}
    for kind, stufen in zeilen.items():
        for i, a in enumerate(stufen):
            v = ev.ansicht(kind, a)
            row = _zeile(C.GEGNER_NAMEN[kind] if i == 0 else "", f"{zahl(a)}", f"{zahl(v.gewinn)} / {zahl(v.ausnutz)}",
                         f"{zahl(v.misch_gewinn)} / {zahl(v.misch_ausnutz)}", zahl(v.gleich_ausnutz)).replace("|  |", "| |")
            assert row in README, row


def test_share_table():
    for i, anteil in enumerate(ev.ANTEILE):
        zellen = [f"{round(anteil * 100)} %"]
        for k in KINDS:
            z = ev.zeilen_anteile(k)[i]
            zellen.append(f"{zahl(z['grenze'], 3)} / {zahl(z['misch'], 3)}")
        assert _zeile(*zellen) in README, _zeile(*zellen)


def test_half_gain_costs_little():
    zeilen = ev.halber_gewinn()
    assert max(z["von_voll"] for z in zeilen) <= 0.063 and min(z["von_voll"] for z in zeilen) > 0
    assert [vielfaches(z["faktor"]) for z in zeilen] == ["7,4", "11", "6,8"]
    assert "höchstens 6,3 %" in README and "selbst bei günstigster Wahl das 6,8- bis 11-Fache an Ausnutzbarkeit" in README
    assert "Für die Hälfte des vollen Mehrgewinns sind es 7,4, 11 und 6,8." in README
    assert "**6,3 %**" in ev.verdict_haelfte(zeilen)[1] and "6,8- bis 11-Fache" in ev.verdict_haelfte(zeilen)[1]


def test_deviations_from_the_plan_at_confidence_a_quarter():
    v = {k: ev.ansicht(k, 0.25) for k in KINDS}
    assert [vielfaches(v[k].verhaeltnis) for k in KINDS] == ["3,5", "4,1", "12"]
    assert [zahl(v[k].gleich_ausnutz) for k in KINDS] == ["0,38", "0,20", "0,90"]
    assert "(erhöht immer: 0,38 statt 0,11)" in README and "(geht immer mit: 0,20 statt 0,05)" in README and "(zufällig: 0,90 statt 0,07)" in README
    assert [zahl(v[k].ausnutz) for k in KINDS] == ["0,11", "0,05", "0,07"]
    assert [ev.prozent(v[k].anteil) for k in KINDS] == ["81 %", "73 %", "33 %"]
    assert "81 % (erhöht immer), 73 % (geht immer mit) und 33 % (zufällig)" in README
    assert "0,80, die gerade Verbindung ergäbe 0,85; bei freier Wahl und demselben Mehrgewinn 0,66" in README
    assert zahl(v["zufall"].misch_ausnutz) == "0,80" and zahl(0.25 * ev.ansicht("zufall", 1.0).ausnutz) == "0,85"
    assert zahl(ev.front_punkt("zufall", 0.25)[1]) == "0,66"


def test_full_gain_is_reached_at_the_named_confidence():
    erste = {k: next(a for a in C.A_STUFEN if ev.ansicht(k, a).gewinn >= ev.ansicht(k, a).voll - 1e-5) for k in KINDS}
    assert erste == {"erhoeher": 0.9, "mitgeher": 0.8, "zufall": 1.0}
    assert "erhöht immer ab *a* = 0,90, geht immer mit ab *a* = 0,80, zufällig erst bei *a* = 1" in README


def test_count_of_steps_where_mixing_is_at_least_twice_as_exploitable():
    stufen = [a for a in C.A_STUFEN if 0 < a < 1]
    assert len(stufen) == 19
    erwartet = {"erhoeher": (9, "9,0", "1,0"), "mitgeher": (10, "16", "1,0"), "zufall": (17, "50", "1,2")}
    for k, (anzahl, groesster, kleinster) in erwartet.items():
        faktoren = [ev.ansicht(k, a).verhaeltnis for a in stufen]
        assert sum(f >= 2 for f in faktoren) == anzahl, k
        assert vielfaches(max(faktoren)) == groesster and zahl(min(faktoren), 1) == kleinster, k
    assert "9 (erhöht immer), 10 (geht immer mit), 17 (zufällig). Der größte Faktor ist 9,0, 16 und 50, der kleinste 1,0, 1,0 und 1,2." in README


def test_no_mixture_beats_the_restricted_response():
    zellen = [(k, a) for k in KINDS for a in C.A_STUFEN if 0 < a < 1]
    assert len(zellen) == 57
    for k, a in zellen:
        v = ev.ansicht(k, a)
        assert v.gleich_ausnutz >= v.ausnutz - 1e-5
    assert "in keiner der 57 Zellen" in README


def test_more_exploitable_best_responses_exist_only_against_the_stubborn_opponents(tab):
    for k in ("erhoeher", "mitgeher"):
        assert tab["gegner"][k]["br_baum_ausnutzbarkeit"] > 2 * ev.ansicht(k, 1.0).ausnutz
    assert tab["gegner"]["zufall"]["br_baum_ausnutzbarkeit"] == pytest.approx(ev.ansicht("zufall", 1.0).ausnutz, abs=1e-5)
    assert "mehr als doppelt so ausnutzbar" in README and "um 3,42 ausnutzbar" in README


def test_the_ambiguous_step():
    v = ev.ansicht("erhoeher", 0.5)
    assert v.mehrdeutig
    assert (zahl(v.gewinn), zahl(v.ausnutz), zahl(v.anderes_ende[0]), zahl(v.anderes_ende[1])) == ("1,85", "0,26", "1,93", "0,34")
    assert "1,85 / 0,26 und 1,93 / 0,34" in README


def test_frontier_and_parameters_named_in_the_readme():
    assert "41 Stützstellen" in README and C.FRONT_PUNKTE + 1 == 41
    assert "in Schritten von 0,05" in README and C.A_STUFEN[1] == 0.05
    assert "bis zu drei Lagen" in README and C.LAGEN_JE_SITZ == 3
    assert "mindestens 1 % der Hände" in README and C.LAGEN_MIN_WEG == 0.01


def test_zufall_is_dearer_in_chips_at_every_share():
    """Preset-Hilfe „Beim Zufallsspieler teurer“."""
    for i in range(len(ev.ANTEILE)):
        z = ev.zeilen_anteile("zufall")[i]["grenze"]
        assert z > ev.zeilen_anteile("erhoeher")[i]["grenze"] and z > ev.zeilen_anteile("mitgeher")[i]["grenze"]


def test_alles_auf_den_gegner_is_the_largest_gain_and_exploitability_on_the_slider():
    """Preset-Hilfe „Alles auf den Gegner“."""
    voll = ev.ansicht("erhoeher", 1.0)
    for a in C.A_STUFEN:
        v = ev.ansicht("erhoeher", a)
        assert v.gewinn <= voll.gewinn + 1e-5 and v.ausnutz <= voll.ausnutz + 1e-5


def test_at_full_gain_mixing_lands_in_the_same_point():
    """Verdikt und README: bei vollem Mehrgewinn ist die beschränkte Antwort so wenig ausnutzbar wie möglich, und Mischen landet dort."""
    for k in KINDS:
        for a in C.A_STUFEN:
            v = ev.ansicht(k, a)
            if v.gewinn >= v.voll - 1e-5:
                assert v.ausnutz == pytest.approx(v.voll_ausnutz, abs=1e-5) and v.gleich_ausnutz == pytest.approx(v.ausnutz, abs=1e-5)
