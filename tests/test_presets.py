"""Presets und Permalink: Vollständigkeit, erlaubte Werte, Einrasten, Unsinn in der Adresszeile."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gan_constants as C
import gan_evaluation as ev
import gan_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_every_preset_has_help_and_valid_values():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert preset["gegner"] in C.GEGNER and preset["a"] in C.A_STUFEN
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_snapping_of_link_values():
    spec = P.SETTING_SPECS["a_slider"]
    assert P.einrasten(spec, 0.33) == 0.35 and P.einrasten(spec, 7.0) == 1.0 and P.einrasten(spec, -3.0) == 0.0
    assert P.einrasten(spec, float("nan")) is None
    assert P.einrasten(P.SETTING_SPECS["gegner_radio"], "zufall") == "zufall"
    assert P.einrasten(P.SETTING_SPECS["gegner_radio"], "abc") is None


@pytest.mark.parametrize("params, gegner, a", [
    ({"g": "zufall", "a": "0.9"}, "zufall", 0.9),
    ({"g": "unbekannt", "a": "x"}, C.DEFAULT_GEGNER, C.DEFAULT_A),
    ({"g": "mitgeher", "a": "0,33"}, "mitgeher", 0.35),
    ({"a": "1e9"}, C.DEFAULT_GEGNER, 1.0),
    ({"a": "nan"}, C.DEFAULT_GEGNER, C.DEFAULT_A),
])
def test_permalink_sets_the_controls(params, gegner, a):
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.radio(key="gegner_radio").value == gegner
    assert at.sidebar.select_slider(key="a_slider").value == a


def test_the_key_figures_of_the_presets():
    """Die Aussagen der Preset-Hilfen."""
    p = C.PRESETS
    viel = ev.ansicht(p["Viel Gewinn, wenig Risiko"]["gegner"], p["Viel Gewinn, wenig Risiko"]["a"])
    assert viel.anteil > 0.75 and viel.ausnutz < 0.25 * viel.voll_ausnutz
    alles = ev.ansicht("erhoeher", 1.0)
    assert alles.gewinn == pytest.approx(alles.voll) and ev.ansicht("erhoeher", 0.95).ausnutz <= alles.ausnutz + 1e-9
    zufall = ev.ansicht("zufall", 0.5)
    for sturer in ("erhoeher", "mitgeher"):
        s = ev.ansicht(sturer, 0.5)
        assert zufall.ausnutz / zufall.anteil > s.ausnutz / s.anteil
