"""Ansichten und Verdikte aus der vorgerechneten Tabelle data/tables.json (erzeugt von tools/make_grid.py, Messungen in gan_messung.py)."""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import gan_constants as C

TABELLE = Path(__file__).resolve().parent / "data" / "tables.json"
NULL = 5e-4                          # Mehrgewinn bzw. Ausnutzbarkeit unter diesem Betrag gilt als null (Anzeige: 0,000)


@lru_cache(maxsize=1)
def tabelle() -> dict:
    return json.loads(TABELLE.read_text(encoding="utf-8"))


def zahl(x: float, stellen: int = 2) -> str:
    """Deutsche Zahl mit Dezimalkomma; -0,00 wird zu 0,00."""
    text = f"{x:.{stellen}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace(".", ",")


def vielfaches(x: float) -> str:
    """Faktor: unter 10 mit einer Nachkommastelle, sonst ganzzahlig."""
    return zahl(x, 1) if x < 10 else zahl(x, 0)


def prozent(anteil: float) -> str:
    return zahl(100 * anteil, 0) + " %"


@dataclass(frozen=True)
class Ansicht:
    art: str
    a: float
    gewinn: float                    # Mehrgewinn der beschränkten Antwort
    ausnutz: float                   # ihre Ausnutzbarkeit
    misch_gewinn: float              # Mischen mit derselben Münze a an beiden Sitzen
    misch_ausnutz: float
    gleich_ausnutz: float            # Ausnutzbarkeit der günstigsten Mischung mit demselben Mehrgewinn
    voll: float                      # voller Mehrgewinn
    voll_ausnutz: float              # Ausnutzbarkeit der am wenigsten ausnutzbaren besten Antwort
    gg_ertrag: float                 # was das beste Gleichgewicht gegen ihn verdient
    br_ertrag: float
    anderes_ende: tuple | None       # (Mehrgewinn, Ausnutzbarkeit) einer ebenfalls optimalen, ausnutzbareren Lösung

    @property
    def anteil(self) -> float:
        return self.gewinn / self.voll

    @property
    def verhaeltnis(self) -> float | None:
        """Ausnutzbarkeit des Mischens (gleicher Mehrgewinn) durch die der beschränkten Antwort; None ohne Gewinn."""
        if self.gewinn < NULL or self.ausnutz < NULL:
            return None
        return self.gleich_ausnutz / self.ausnutz

    @property
    def mehrdeutig(self) -> bool:
        return self.anderes_ende is not None and self.anderes_ende[1] - self.ausnutz > 1e-4


def ansicht(art: str, a: float) -> Ansicht:
    e = tabelle()["gegner"][art]
    stufe = e["stufen"][f"{a:.2f}"]
    voll_ausnutz = e["stufen"]["1.00"]["rnr"][1]
    ende = stufe.get("rnr_ende")
    return Ansicht(art, a, stufe["rnr"][0], stufe["rnr"][1], stufe["mix"][0], stufe["mix"][1], stufe["mix_gleich"],
                   e["voll"], voll_ausnutz, e["gg_ertrag"], e["br_ertrag"], tuple(ende) if ende else None)


def front_punkt(art: str, anteil: float) -> tuple[float, float]:
    """(Ausnutzbarkeit der Grenzkurve, Ausnutzbarkeit des Mischens) für den Anteil `anteil` des vollen Mehrgewinns (Vielfaches von 1/40)."""
    e = tabelle()["gegner"][art]
    k = round(anteil * C.FRONT_PUNKTE)
    return e["front"][k][1], e["mischkurve"][k][1]


ANTEILE = (0.25, 0.5, 0.75, 0.9, 1.0)


def zeilen_anteile(art: str) -> list[dict]:
    voll_ausnutz = tabelle()["gegner"][art]["stufen"]["1.00"]["rnr"][1]
    zeilen = []
    for anteil in ANTEILE:
        grenze, misch = front_punkt(art, anteil)
        zeilen.append({"anteil": anteil, "grenze": grenze, "misch": misch, "von_voll": grenze / voll_ausnutz,
                       "faktor": misch / grenze if grenze >= NULL else None})
    return zeilen


def halber_gewinn() -> list[dict]:
    """Je Gegner: was die Hälfte des vollen Mehrgewinns an Ausnutzbarkeit kostet."""
    return [{"art": art, **zeilen_anteile(art)[1]} for art in C.GEGNER]


def verdict_frage(v: Ansicht) -> tuple[str, str]:
    """Verdikt der Kernfrage als (Art, Text); rein, die Tests prüfen Schwellen und Zahlen an handgesetzten Ansichten."""
    gegner = C.GEGNER_RELATIV[v.art]
    if v.a == 0 or v.gewinn < NULL:
        return "info", (f"Bei Vertrauen {zahl(v.a)} spielen Sie wie das beste Gleichgewicht gegen den Gegner, {gegner}: "
                        "kein Mehrgewinn, aber auch nicht ausnutzbar.")
    if v.gewinn >= v.voll - 1e-5:
        return "warning", (f"Gegen den Gegner, {gegner}, holen Sie hier den vollen Mehrgewinn von **{zahl(v.gewinn)}** Chips je Hand und sind um "
                           f"**{zahl(v.ausnutz)}** ausnutzbar. Weniger ausnutzbar ist dieser Gewinn nicht zu haben: Mischen landet im selben Punkt.")
    kopf = (f"Gegen den Gegner, {gegner}, holt die beschränkte Antwort **{zahl(v.gewinn)}** Chips Mehrgewinn je Hand "
            f"({prozent(v.anteil)} des vollen) und ist um **{zahl(v.ausnutz, 3)}** ausnutzbar. Für denselben Gewinn muss selbst die günstigste Mischung "
            f"**{zahl(v.gleich_ausnutz, 3)}** in Kauf nehmen")
    r = v.verhaeltnis
    if r is None:
        return "info", kopf + "."
    if r >= C.VERHAELTNIS_DEUTLICH:
        return "success", kopf + f", das **{vielfaches(r)}-Fache**."
    if r > 1.05:
        return "info", kopf + f", nur das {vielfaches(r)}-Fache: hier ist der Vorteil des Abwägens klein."
    return "info", kopf + ": hier gibt es praktisch keinen Unterschied zum Mischen."


def verdict_gegner(ansichten: list[Ansicht]) -> tuple[str, str]:
    """Verdikt des ersten Experiments: bei wie vielen Gegnern ist Mischen (gleicher Mehrgewinn) mindestens doppelt so ausnutzbar?"""
    a = ansichten[0].a
    mit_gewinn = [v for v in ansichten if v.verhaeltnis is not None]
    deutlich = [v for v in mit_gewinn if v.verhaeltnis >= C.VERHAELTNIS_DEUTLICH]
    if not mit_gewinn:
        return "info", f"Bei Vertrauen {zahl(a)} holt die beschränkte Antwort gegen keinen Gegner einen Mehrgewinn: nichts zu vergleichen."
    text = (f"Bei Vertrauen {zahl(a)} ist das Mischen für denselben Mehrgewinn bei **{len(deutlich)} von {len(mit_gewinn)}** Gegnern "
            "mindestens doppelt so ausnutzbar wie die beschränkte Antwort.")
    return ("success" if len(deutlich) == len(mit_gewinn) else "info"), text


def verdict_haelfte(zeilen: list[dict]) -> tuple[str, str]:
    """Verdikt des zweiten Experiments: die Hälfte des vollen Mehrgewinns im Verhältnis zur Ausnutzbarkeit des vollen."""
    hoechstens = math.ceil(max(z["von_voll"] for z in zeilen) * 1000) / 10        # aufgerundet: "höchstens" bleibt wahr
    faktoren = [z["faktor"] for z in zeilen]
    return "success", (f"Die Hälfte des vollen Mehrgewinns kostet bei allen drei Gegnern höchstens **{zahl(hoechstens, 1)} %** der Ausnutzbarkeit, "
                       f"die der volle Gewinn kostet. Gleichgewicht und beste Antwort zu mischen braucht für diese Hälfte selbst bei günstigster "
                       f"Wahl das {vielfaches(min(faktoren))}- bis {vielfaches(max(faktoren))}-Fache.")


# --- Lagen (Ansicht 2) ------------------------------------------------------------------------------------------------------------


def _zug_wort(zug: str, nach_erhoehung: bool) -> str:
    if zug == "f":
        return "Aufgeben"
    if zug == "r":
        return "Erhöhen"
    return "Mitgehen" if nach_erhoehung else "Schieben"


def verlauf_text(h: str, sitz: int) -> str:
    """Der Verlauf einer Wettrunde in Worten; der erste Spieler der Runde ist Platz 0, `sitz` ist Ihr Platz."""
    if not h:
        return "noch nichts"
    teile = []
    for k, zug in enumerate(h):
        wer = "Sie" if k % 2 == sitz else "Gegner"
        if zug == "f":
            verb = "geben auf" if wer == "Sie" else "gibt auf"
        elif zug == "r":
            verb = "erhöhen" if wer == "Sie" else "erhöht"
        elif k > 0 and h[k - 1] == "r":
            verb = "gehen mit" if wer == "Sie" else "geht mit"
        else:
            verb = "schieben" if wer == "Sie" else "schiebt"
        teile.append(f"{wer} {verb}")
    return ", ".join(teile)


def zuege_text(zuege: list[str], wahrsch: list[float], verlauf: str) -> str:
    nach_erhoehung = verlauf.endswith("r")
    return ", ".join(f"{_zug_wort(z, nach_erhoehung)} {prozent(p)}" for z, p in zip(zuege, wahrsch))


def lagen_zeilen(art: str, a: float) -> list[dict]:
    zeilen = []
    for lage in tabelle()["gegner"][art]["lagen"].get(f"{a:.2f}", []):
        sitz = lage["sitz"]
        aktuell = lage["runde2"] if lage["offen"] is not None else lage["runde1"]
        bisher = verlauf_text(lage["runde1"], sitz)
        if lage["offen"] is not None:
            bisher = f"Runde 1: {bisher}. Runde 2: {verlauf_text(lage['runde2'], sitz)}"
        zeilen.append({
            "Sitz": C.SITZ_NAMEN[sitz],
            "Ihre Karte": C.RANG_NAMEN[lage["karte"]],
            "Karte auf dem Tisch": "noch keine" if lage["offen"] is None else C.RANG_NAMEN[lage["offen"]],
            "Bisher": bisher,
            "Gleichgewicht": zuege_text(lage["zuege"], lage["gg"], aktuell),
            "Beschränkte Antwort": zuege_text(lage["zuege"], lage["antwort"], aktuell),
            "Kommt vor in": prozent(lage["gewicht"]) + " der Hände",
        })
    return zeilen
