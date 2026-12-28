"""Den Schwachen ausnutzen: Gleichgewicht oder Gewinn? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Leduc-Poker: Ein schwacher Gegner macht immer denselben Fehler. Wie viel mehr lässt sich aus ihm holen, und wie ausnutzbar wird man dabei selbst? Verglichen werden die beschränkte
Antwort (Johanson, Zinkevich, Bowling 2007) und das Mischen von Gleichgewicht und bester Antwort. Die Zahlen sind vorgerechnet (tools/make_grid.py, data/tables.json).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas  # noqa: F401  (vor Plotly laden: beim Kaltstart sah Plotly sonst ein halb geladenes pandas)
import streamlit as st

import gan_constants as C
import gan_evaluation as ev
from gan_evaluation import prozent, zahl
from gan_layout import dunkles_design, kopf_css
from gan_pdf_export import bericht
from gan_presets import init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from gan_visualization import build_kurve

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Den Schwachen ausnutzen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _pdf(art, a):
    v = ev.ansicht(art, a)
    return bericht(v, ev.lagen_zeilen(art, a), ev.verdict_frage(v)[1])


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in gan_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Den Schwachen ausnutzen: Gleichgewicht oder Gewinn?")
st.markdown(
    """
Spielt Ihr Gegner einen festen Fehler, können Sie oft mehr gewinnen als mit dem **Gleichgewicht**. Dafür müssen Sie die Gleichgewichte verlassen, und dann sind Sie selbst **ausnutzbar**.
Diese Demo misst an **Leduc-Poker** (sechs Karten, zwei Setzrunden), was der **Mehrgewinn** kostet, und vergleicht zwei Wege: die **beschränkte Antwort** und das **Mischen** von Gleichgewicht
und bester Antwort. Weiter unten: zwei **🔬 Experimente**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die beschränkte Antwort", expanded=True):
    st.markdown(
        """
1. **Der Gegner:** Er macht immer denselben Fehler (er erhöht immer, geht immer mit oder spielt zufällig). Sie kennen diesen Fehler.
2. **Ihr Vertrauen a:** Sie nehmen an, dass sich der Gegner in einem Anteil *a* der Hände an seinen Fehler hält und Sie in den übrigen bestmöglich angreift.
3. **Die Antwort:** Sie spielen die Strategie, die gegen diese Annahme am meisten bringt. Bei *a* = 0 ist das ein Gleichgewicht, bei *a* = 1 die beste Antwort auf den Fehler.
4. **Zum Vergleich das Mischen:** vor jeder Hand eine Münze, mit Wahrscheinlichkeit *a* die beste Antwort, sonst das Gleichgewicht. Für den Vergleich bei **gleichem Mehrgewinn** darf das
Mischen Gleichgewicht, beste Antwort und eine Münze je Sitz so wählen, dass es am wenigsten ausnutzbar ist.

**Zwei Maße**, beide in Chips je Hand als Mittel beider Sitze (einmal fangen Sie an, einmal der Gegner):
**Mehrgewinn** ist, was Sie gegen diesen Gegner mehr holen als mit dem Gleichgewicht, das gegen ihn am meisten bringt.
**Ausnutzbarkeit** ist, was ein Gegner, der Ihre Strategie kennt und bestmöglich antwortet, über den Wert des Spiels hinaus gewinnt. Beide Sitze zusammen wäre das Doppelte.

**Leduc in einem Satz:** Jeder zahlt 1 ein und bekommt eine Karte (Bube, Dame oder König, je zweimal im Spiel); es folgen eine Setzrunde (Erhöhung um 2), eine Karte für alle und
eine zweite Setzrunde (Erhöhung um 4), höchstens zwei Erhöhungen je Runde; ein Paar mit der Tischkarte schlägt alles, sonst die höhere Karte, bei gleicher Karte wird geteilt.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    art = st.radio("Schwacher Gegner", C.GEGNER, format_func=lambda g: C.GEGNER_NAMEN[g], key="gegner_radio")
    st.caption(C.GEGNER_BESCHREIBUNG[art])
    a = st.select_slider("Vertrauen a", options=list(C.A_STUFEN), format_func=zahl, key="a_slider",
                         help="Anteil der Hände, in denen sich der Gegner laut Ihrer Annahme an seinen Fehler hält. 0 = Gleichgewicht, 1 = beste Antwort auf den Fehler.")

sync_query_params({"gegner_radio": art, "a_slider": a})

tabelle = ev.tabelle()["gegner"][art]
v = ev.ansicht(art, a)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3 = st.columns(3)
m1.metric("Mehrgewinn", zahl(v.gewinn, 3), delta=f"{prozent(v.anteil)} des vollen", delta_color="off",
          help=f"In Chips je Hand, Mittel beider Sitze. Gegenüber dem Gleichgewicht, das gegen diesen Gegner am meisten bringt; es holt {zahl(v.gg_ertrag, 3)} Chips je Hand, die beste Antwort {zahl(v.br_ertrag, 3)}.")
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color="inverse" (weniger ausnutzbar ist besser).
differenz = v.ausnutz - v.gleich_ausnutz
m2.metric("Ausnutzbarkeit", zahl(v.ausnutz, 3), delta=f"{zahl(differenz, 3)} gegen Mischen", delta_color="inverse" if abs(differenz) >= ev.NULL else "off",
          help="Was ein Gegner, der Ihre Strategie kennt, über den Wert des Spiels hinaus gewinnt (Chips je Hand, Mittel beider Sitze).")
m3.metric("Mischen ausnutzbar", zahl(v.gleich_ausnutz, 3), delta="bei gleichem Gewinn", delta_color="off",
          help="Ausnutzbarkeit (Chips je Hand) der günstigsten Mischung aus Gleichgewicht und bester Antwort, die denselben Mehrgewinn holt: "
               "Gleichgewicht, beste Antwort und eine Münze je Sitz sind dafür frei gewählt.")
st.plotly_chart(build_kurve(tabelle, v), width="stretch", key="main_chart")
st.caption(
    "Grün: die Grenze (kleinste Ausnutzbarkeit für jeden Mehrgewinn), auf der die beschränkte Antwort liegt. Orange gestrichelt: die "
    "günstigste Mischung für jeden Mehrgewinn. Raute: Ihr Punkt; gepunktet: der Abstand zur günstigsten Mischung mit demselben Mehrgewinn. "
    "Kreis: eine Münze a für beide Sitze mit dem Gleichgewicht, das gegen ihn am meisten bringt; er kann rechts der orangen Linie liegen, "
    "weil dort Gleichgewicht und Münze je Sitz frei gewählt sind."
)
if v.mehrdeutig:
    st.info(
        f"Bei diesem Vertrauen sind mehrere Antworten gleich gut. Gezeigt ist die am wenigsten ausnutzbare; eine andere holt {zahl(v.anderes_ende[0], 3)} Mehrgewinn "
        f"bei Ausnutzbarkeit {zahl(v.anderes_ende[1], 3)}."
    )
if st.button("📄 PDF-Bericht erstellen", key="pdf_erstellen"):
    st.download_button("PDF herunterladen", data=_pdf(art, a), file_name="gegner-ausnutzen.pdf", mime="application/pdf", key="pdf_laden")

# --- Was ändert sich im Spiel --------------------------------------------------------------------------------------------------------------

st.markdown("## 🔎 Was ändert sich im Spiel?")
zeilen = ev.lagen_zeilen(art, a)
if a == 0:
    st.info("Bei Vertrauen 0 spielen Sie das Gleichgewicht: keine Änderung.")
elif zeilen:
    st.dataframe(zeilen, width="stretch", hide_index=True, key="lagen_tabelle")
    st.caption(
        "Je Sitz bis zu drei Lagen, in denen Häufigkeit mal Unterschied am größten ist; jede kommt in mindestens 1 % der Hände vor. Gezeigt werden "
        "nur Lagen, in denen alle gleich guten Lösungen dasselbe tun."
    )
else:
    st.info("Bei dieser Einstellung gibt es keine Lage, die oft genug vorkommt, sich deutlich unterscheidet und in allen gleich guten Lösungen gleich ist.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was kostet der Mehrgewinn, verglichen mit dem Mischen?")
kind, text = ev.verdict_frage(v)
getattr(st, kind)(text)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Wie teuer ist es je Gegner?")
st.caption("Alle drei Gegner bei dem Vertrauen a aus der Seitenleiste. Ausnutzbarkeit und Mehrgewinn in Chips je Hand.")
ansichten = [ev.ansicht(g, a) for g in C.GEGNER]
st.dataframe(
    [{"Gegner": C.GEGNER_NAMEN[x.art], "Mehrgewinn": zahl(x.gewinn, 3), "vom vollen": prozent(x.anteil), "Ausnutzbarkeit": zahl(x.ausnutz, 3),
      "Mischen, gleicher Gewinn": zahl(x.gleich_ausnutz, 3), "Ausnutzbarkeit bei vollem Gewinn": zahl(x.voll_ausnutz, 3)} for x in ansichten],
    width="stretch", hide_index=True, key="gegner_tabelle",
)
kind, text = ev.verdict_gegner(ansichten)
getattr(st, kind)(text)

st.markdown("---")

st.subheader("🔬 Experiment: Was kostet die Hälfte des Gewinns?")
st.caption("Für feste Anteile am vollen Mehrgewinn: die kleinste Ausnutzbarkeit (Grenze) und die der günstigsten Mischung. Unabhängig vom Vertrauen in der Seitenleiste.")
st.dataframe(
    [{"Gegner": C.GEGNER_NAMEN[g], "Anteil am vollen Gewinn": prozent(z["anteil"]), "Ausnutzbarkeit Grenze": zahl(z["grenze"], 3),
      "Ausnutzbarkeit Mischen": zahl(z["misch"], 3), "Grenze in % der vollen": prozent(z["von_voll"])} for g in C.GEGNER for z in ev.zeilen_anteile(g)],
    width="stretch", hide_index=True, key="anteile_tabelle",
)
kind, text = ev.verdict_haelfte(ev.halber_gewinn())
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(
        """
| Annahme | Was passiert, wenn sie nicht stimmt |
|---|---|
| **Sie kennen den Fehler des Gegners genau.** | Die Demo schätzt ihn nicht aus gespielten Händen. Wer ihn schätzt, rechnet mit einer Annahme, die Zufallsfehler enthält; was das kostet, ist hier nicht gemessen. |
| **Der Gegner behält seinen Fehler bei.** | Er kann sich anpassen, sobald Sie abweichen. Die Ausnutzbarkeit sagt, wie viel er dann höchstens holt; die Demo simuliert das Anpassen nicht. |
| **Ein Spiel, drei feste Gegner, Leduc.** | Die Zahlen gelten für dieses kleine Spiel und diese drei Gegner. Wie groß sie bei anderen Spielen oder Gegnern sind, ist nicht gemessen. |
| **Nur eine Hand.** | Sicheres Ausnutzen im wiederholten Spiel (erst gewinnen, dann riskieren) ist ein eigenes Thema und nicht nachgebaut. |
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben:** das Spiel in Sequenzform (Auszahlungsmatrix $M$ aus Ihrer Sicht, Nebenbedingungen $E x = e$ für Ihre Strategie $x \ge 0$, $F y = f$ für die des Gegners) und die feste
Strategie $y_{\mathrm{fix}}$ des schwachen Gegners. **Gesucht:** eine Strategie $x$.

| Symbol | Bedeutung |
|---|---|
| $x$ | Ihr Realisierungsplan: Wahrscheinlichkeit jeder Ihrer Zugfolgen |
| $c = M y_{\mathrm{fix}}$ | Ertrag jeder Zugfolge gegen den schwachen Gegner |
| $v$ | Wert des Spiels aus Ihrer Sicht (je Sitz) |
| $a$ | Vertrauen: Anteil, mit dem der Gegner seinen Fehler spielt |

Die **beschränkte Antwort** löst $\max_x \; a\, c^{\top} x + (1-a) \min_y x^{\top} M y$. Das innere Minimum wird durch sein Dual ersetzt: $\min_y x^{\top} M y = \max q_0$ unter
$F^{\top} q \le M^{\top} x$. Damit ist es ein lineares Programm (Johanson, Zinkevich, Bowling 2007 beschreiben dieselbe Idee als Spiel mit einem verdeckten Zufallszug, der den Gegner mit
Wahrscheinlichkeit $a$ auf $y_{\mathrm{fix}}$ festlegt).

**Eindeutigkeit:** Unter allen optimalen $x$ wird in einem zweiten LP das am wenigsten ausnutzbare gewählt (bei $a = 0$ das gegen $y_{\mathrm{fix}}$ beste Gleichgewicht).

**Maße** je Sitz, gemittelt über beide: $\text{Mehrgewinn} = c^{\top} x - c^{\top} x_{\mathrm{GG}}$ und $\text{Ausnutzbarkeit} = v - \min_y x^{\top} M y$.

**Mischen:** je Sitz $x = a\, x_{\mathrm{BA}} + (1-a)\, x_{\mathrm{GG}}$ mit einer besten Antwort $x_{\mathrm{BA}}$ und einem Gleichgewicht $x_{\mathrm{GG}}$. Beide sind nicht eindeutig.
Mit **derselben Münze** $a$ (Kreis) ist $x_{\mathrm{GG}}$ das gegen $y_{\mathrm{fix}}$ beste Gleichgewicht, $x_{\mathrm{BA}}$ die für das Mischen günstigste beste Antwort; der Mehrgewinn ist dann
linear in $a$. Für **denselben Mehrgewinn** (Vergleich) sind Gleichgewicht, beste Antwort und eine Münze je Sitz frei gewählt: ein LP über beide Sitze sucht die am wenigsten ausnutzbare
solche Mischung mit Mehrgewinn $\ge G$.

**Grenze:** die kleinste mittlere Ausnutzbarkeit zu einem Mehrgewinn $\ge G$, als ein LP über beide Sitze. Kein Mischen kann darunter liegen, denn jede Mischung ist selbst eine
zulässige Strategie. Satz 1 bei Johanson u. a. sagt: jede beschränkte Antwort mit $a \in (0, 1]$ ist eine beste Antwort unter den Strategien, die höchstens ein bestimmtes Maß ausnutzbar sind. Das folgt
direkt: eine Strategie, die nicht ausnutzbarer ist und mehr gewinnt, hätte im Ziel $a\, c^{\top} x + (1-a) \min_y x^{\top} M y$ einen höheren Wert.

**Literatur.** Johanson, M., Zinkevich, M., Bowling, M. (2007): Computing Robust Counter-Strategies. Advances in Neural Information Processing Systems 20 (NIPS 2007).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
