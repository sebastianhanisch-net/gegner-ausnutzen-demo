"""Verdikte an von Hand gesetzten Werten: jede Schwelle und jede Zahl im Text."""

import dataclasses

import gan_evaluation as ev


def _view(**kw):
    base = dict(art="erhoeher", a=0.25, gewinn=1.0, ausnutz=0.1, misch_gewinn=0.5, misch_ausnutz=0.12, gleich_ausnutz=0.3,
                voll=2.0, voll_ausnutz=0.5, gg_ertrag=0.4, br_ertrag=2.4, anderes_ende=None)
    base.update(kw)
    return ev.Ansicht(**base)


def test_number_format_uses_decimal_comma_and_no_negative_zero():
    assert ev.zahl(1.234) == "1,23" and ev.zahl(-0.0001) == "0,00" and ev.zahl(-0.5) == "-0,50"
    assert ev.vielfaches(3.64) == "3,6" and ev.vielfaches(14.4) == "14"
    assert ev.prozent(0.812) == "81 %"


def test_clear_advantage_names_gain_share_gap_and_multiple():
    kind, text = ev.verdict_frage(_view())
    assert kind == "success"
    for stueck in ("**1,00**", "50 % des vollen", "**0,100**", "**0,300**", "**3,0-Fache**"):
        assert stueck in text, stueck


def test_the_opponent_is_named_in_a_grammatical_relative_clause():
    saetze = {"erhoeher": "der immer erhöht", "mitgeher": "der immer mitgeht", "zufall": "der zufällig spielt"}
    for art, satz in saetze.items():
        for kw in ({}, {"a": 0.0, "gewinn": 0.0}, {"gewinn": 2.0}):
            assert f"den Gegner, {satz}" in ev.verdict_frage(_view(art=art, **kw))[1], (art, kw)


def test_threshold_of_two_is_inclusive_and_small_advantage_is_info():
    assert ev.verdict_frage(_view(gleich_ausnutz=0.2))[0] == "success"
    kind, text = ev.verdict_frage(_view(gleich_ausnutz=0.19))
    assert kind == "info" and "nur das 1,9-Fache" in text


def test_almost_no_difference_is_said_as_such():
    kind, text = ev.verdict_frage(_view(gleich_ausnutz=0.104))
    assert kind == "info" and "praktisch keinen Unterschied" in text


def test_full_gain_is_a_warning_with_gain_and_gap():
    kind, text = ev.verdict_frage(_view(gewinn=2.0, ausnutz=0.5))
    assert kind == "warning" and "**2,00**" in text and "**0,50**" in text and "Mischen landet im selben Punkt" in text


def test_confidence_zero_or_no_gain_gives_the_equilibrium_text():
    for v in (_view(a=0.0, gewinn=0.0, ausnutz=0.0), _view(gewinn=0.0)):
        kind, text = ev.verdict_frage(v)
        assert kind == "info" and "kein Mehrgewinn" in text and v.verhaeltnis in (None, v.verhaeltnis)
    assert _view(gewinn=0.0).verhaeltnis is None and _view(ausnutz=0.0).verhaeltnis is None


def test_opponent_comparison_counts_the_clear_cases():
    views = [_view(), _view(gleich_ausnutz=0.19), _view(gewinn=0.0, ausnutz=0.0)]
    kind, text = ev.verdict_gegner(views)
    assert kind == "info" and "**1 von 2**" in text and "0,25" in text
    kind, text = ev.verdict_gegner([_view(), _view(gleich_ausnutz=0.2)])
    assert kind == "success" and "**2 von 2**" in text
    assert "nichts zu vergleichen" in ev.verdict_gegner([_view(gewinn=0.0, ausnutz=0.0)])[1]


def test_half_gain_verdict_names_maximum_share_and_range_of_multiples():
    rows = [{"von_voll": 0.02, "faktor": 7.4}, {"von_voll": 0.0612, "faktor": 12.3}, {"von_voll": 0.03, "faktor": 8.0}]
    kind, text = ev.verdict_haelfte(rows)
    assert kind == "success" and "**6,2 %**" in text and "7,4- bis 12-Fache" in text          # 6,12 % wird aufgerundet


def test_ambiguity_flag_needs_a_clearly_more_exploitable_other_end():
    assert not _view().mehrdeutig
    assert not _view(anderes_ende=(1.0, 0.10001)).mehrdeutig
    assert _view(anderes_ende=(1.1, 0.2)).mehrdeutig


def test_history_and_moves_read_as_sentences():
    assert ev.verlauf_text("", 0) == "noch nichts"
    assert ev.verlauf_text("rc", 0) == "Sie erhöhen, Gegner geht mit"
    assert ev.verlauf_text("rc", 1) == "Gegner erhöht, Sie gehen mit"
    assert ev.verlauf_text("cr", 1) == "Gegner schiebt, Sie erhöhen"
    assert ev.verlauf_text("crf", 0) == "Sie schieben, Gegner erhöht, Sie geben auf"
    assert ev.zuege_text(["f", "c", "r"], [0.0, 0.25, 0.75], "r") == "Aufgeben 0 %, Mitgehen 25 %, Erhöhen 75 %"
    assert ev.zuege_text(["c", "r"], [1.0, 0.0], "") == "Schieben 100 %, Erhöhen 0 %"


def test_ansicht_properties():
    v = _view()
    assert v.anteil == 0.5 and v.verhaeltnis == 0.3 / 0.1
    assert dataclasses.replace(v, gewinn=0.0).verhaeltnis is None
