"""AppTest-Rauchtests: Start, jeder Gegner an den Reglerrändern, PDF-Knopf, die Lagen-Tabelle und die Verdikte."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gan_constants as C
import gan_evaluation as ev
from gan_pdf_export import bericht

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(**params) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for key, value in params.items():
        at.query_params[key] = value
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_with_result_tables_and_verdicts():
    at = _fresh_app()
    assert len(at.metric) == 3 and len(at.dataframe) == 3 and len(at.get("plotly_chart")) == 1
    v = ev.ansicht(C.DEFAULT_GEGNER, C.DEFAULT_A)
    assert at.metric[0].value == ev.zahl(v.gewinn, 3) and at.metric[1].value == ev.zahl(v.ausnutz, 3)
    assert ev.verdict_frage(v)[1] in [m.value for m in at.success] + [m.value for m in at.info] + [m.value for m in at.warning]


@pytest.mark.parametrize("gegner", C.GEGNER)
@pytest.mark.parametrize("a", ["0", "0.5", "1"])
def test_each_opponent_at_the_ends_and_the_middle(gegner, a):
    at = _fresh_app(g=gegner, a=a)
    assert not at.error


def test_confidence_zero_explains_the_empty_table():
    at = _fresh_app(a="0")
    assert any("keine Änderung" in m.value for m in at.info)
    assert len(at.dataframe) == 2


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    for index, label in enumerate(labels):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_the_ambiguous_step_shows_the_note():
    at = _fresh_app(g="erhoeher", a="0.5")
    assert any("mehrere Antworten gleich gut" in m.value for m in at.info)
    assert not any("mehrere Antworten gleich gut" in m.value for m in _fresh_app().info)


def test_the_pdf_report_is_produced_for_every_opponent_and_setting():
    for art in C.GEGNER:
        for a in C.A_STUFEN:
            v = ev.ansicht(art, a)
            data = bericht(v, ev.lagen_zeilen(art, a), ev.verdict_frage(v)[1])
            assert data[:4] == b"%PDF" and len(data) > 1000, (art, a)


def test_every_setting_has_a_view_and_a_verdict():
    for art in C.GEGNER:
        for a in C.A_STUFEN:
            v = ev.ansicht(art, a)
            kind, text = ev.verdict_frage(v)
            assert kind in ("success", "info", "warning") and text
            assert ev.verdict_gegner([ev.ansicht(g, a) for g in C.GEGNER])[1]
            for row in ev.lagen_zeilen(art, a):
                assert row["Sitz"] in C.SITZ_NAMEN and row["Ihre Karte"] in C.RANG_NAMEN
