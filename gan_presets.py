"""Permalink (Begrenzen und Einrasten), Presets und Hervorhebung des aktiven Presets (Standardmuster aus dem Demo-Portfolio)."""

from dataclasses import dataclass

import streamlit as st

import gan_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object = None                 # kleinster Wert bzw. erste Wahl
    hi: object = None                 # größter Wert bzw. letzte Wahl
    options: tuple = ()               # erlaubte Werte (Wahl oder Stufen)


SETTING_SPECS = {
    "gegner_radio": SettingSpec("g", str, C.DEFAULT_GEGNER, C.GEGNER[0], C.GEGNER[-1], C.GEGNER),
    "a_slider": SettingSpec("a", float, C.DEFAULT_A, C.A_STUFEN[0], C.A_STUFEN[-1], C.A_STUFEN),
}
PRESET_KEYS = {"gegner": "gegner_radio", "a": "a_slider"}


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def einrasten(spec: SettingSpec, wert):
    """Ein Wert aus der Adresszeile auf die erlaubten Werte: Zahlen auf die nächste Stufe, unbekannte Namen werden verworfen (None)."""
    if not spec.options:
        return wert
    if spec.caster is float:
        if wert != wert:                  # NaN
            return None
        return min(spec.options, key=lambda o: abs(o - wert))
    return wert if wert in spec.options else None


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen (auf Stufen eingerastet, Unsinn verworfen)."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                wert = spec.caster(str(qp[spec.url_param]).replace(",", ".") if spec.caster is float else qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            wert = einrasten(spec, wert)
            if wert is not None:
                st.session_state[state_key] = wert
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
               for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")
