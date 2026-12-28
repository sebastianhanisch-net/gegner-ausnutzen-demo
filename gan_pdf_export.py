"""PDF-Bericht zur gewählten Einstellung (fpdf2, Kernschrift: nur Latin-1, deshalb ohne Gedankenstrich und Pfeile)."""

from fpdf import FPDF

import gan_constants as C
from gan_evaluation import Ansicht, zahl


def _latin(text: str) -> str:
    ersatz = {"–": "-", "—": "-", "…": "...", "„": '"', "“": '"', "→": "->", "≤": "<=", "≥": ">="}
    for alt, neu in ersatz.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def bericht(v: Ansicht, lagen: list[dict], verdikt: str) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def zeile(text, groesse=11, stil="", hoehe=6):
        pdf.set_font("Helvetica", stil, groesse)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, hoehe, _latin(text), new_x="LMARGIN", new_y="NEXT")

    zeile("Den Schwachen ausnutzen: Gleichgewicht oder Gewinn?", 15, "B", 9)
    zeile(f"Schwacher Gegner: {C.GEGNER_NAMEN[v.art]}; Vertrauen a = {zahl(v.a)}. Leduc-Poker, Chips je Hand, Mittel beider Sitze.")
    pdf.ln(3)
    zeile("Ergebnis", 12, "B", 7)
    zeile(f"Beschränkte Antwort: Mehrgewinn {zahl(v.gewinn, 3)}, Ausnutzbarkeit {zahl(v.ausnutz, 3)}.")
    zeile(f"Mischen mit demselben a: Mehrgewinn {zahl(v.misch_gewinn, 3)}, Ausnutzbarkeit {zahl(v.misch_ausnutz, 3)}.")
    zeile(f"Günstigste Mischung mit demselben Mehrgewinn: Ausnutzbarkeit {zahl(v.gleich_ausnutz, 3)}.")
    zeile(f"Voller Mehrgewinn: {zahl(v.voll, 3)} bei Ausnutzbarkeit {zahl(v.voll_ausnutz, 3)}.")
    pdf.ln(2)
    zeile(verdikt.replace("**", ""))
    if lagen:
        pdf.ln(3)
        zeile("Lagen, in denen sich das Spiel ändert", 12, "B", 7)
        for lage in lagen:
            zeile(f"{lage['Sitz']}; Karte {lage['Ihre Karte']}, Tisch: {lage['Karte auf dem Tisch']}. Bisher: {lage['Bisher']}.", 10, "B", 5)
            zeile(f"Gleichgewicht: {lage['Gleichgewicht']}. Beschränkte Antwort: {lage['Beschränkte Antwort']}.", 10, "", 5)
            pdf.ln(1)
    return bytes(pdf.output())
