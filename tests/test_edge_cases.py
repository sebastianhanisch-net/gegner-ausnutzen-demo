"""Randfälle: alle Regler-Stufen jedes Gegners (auch 0 und 1), leere Vergleiche, Zahlenformat, PDF mit allen Zeichen, keine Platzhalter des Gerüsts."""

from pathlib import Path

import pytest

import gan_constants as C
import gan_evaluation as ev
from gan_pdf_export import bericht

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("kind", C.GEGNER)
def test_every_step_of_the_slider_has_a_sensible_view_verdict_and_table(kind):
    for a in C.A_STUFEN:
        v = ev.ansicht(kind, a)
        assert -1e-6 <= v.gewinn <= v.voll + 1e-6 and -1e-6 <= v.ausnutz <= v.voll_ausnutz + 1e-6, a
        assert -1e-6 <= v.misch_gewinn <= v.voll + 1e-6 and v.ausnutz - 1e-5 <= v.gleich_ausnutz <= v.voll_ausnutz + 1e-5, a
        art, text = ev.verdict_frage(v)
        assert art in ("success", "info", "warning") and text and "nan" not in text, a
        for zeile in ev.lagen_zeilen(kind, a):
            assert all(zeile.values()), a


def test_confidence_zero_has_no_gain_no_ratio_and_no_situations():
    for kind in C.GEGNER:
        v = ev.ansicht(kind, 0.0)
        assert v.verhaeltnis is None and not v.mehrdeutig and ev.lagen_zeilen(kind, 0.0) == []
        assert ev.verdict_frage(v)[0] == "info"
    art, text = ev.verdict_gegner([ev.ansicht(k, 0.0) for k in C.GEGNER])
    assert art == "info" and "nichts zu vergleichen" in text


def test_number_format_has_no_negative_zero_and_a_decimal_comma():
    assert ev.zahl(-1e-9) == "0,00" and ev.zahl(1.5) == "1,50" and ev.zahl(-0.5, 3) == "-0,500"
    assert ev.vielfaches(9.94) == "9,9" and ev.vielfaches(67.3) == "67" and ev.prozent(0.812) == "81 %"


@pytest.mark.parametrize("a", [0.0, 0.5, 1.0])
def test_pdf_report_is_built_at_the_slider_ends(a):
    for kind in C.GEGNER:
        v = ev.ansicht(kind, a)
        daten = bericht(v, ev.lagen_zeilen(kind, a), ev.verdict_frage(v)[1])
        assert daten[:5] == b"%PDF-" and len(daten) > 1000


def test_no_placeholder_of_the_skeleton_is_left():
    platzhalter = ("TO" + "DO", "Kandi" + "daten")
    for pfad in ROOT.rglob("*"):
        if pfad.is_file() and pfad.suffix in (".py", ".md", ".toml", ".txt", ".yml") and ".git" not in pfad.parts and pfad != Path(__file__).resolve():
            text = pfad.read_text(encoding="utf-8")
            assert not any(p in text for p in platzhalter), pfad


def test_the_app_port_is_not_fixed_for_the_cloud():
    config = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert "port" not in config
