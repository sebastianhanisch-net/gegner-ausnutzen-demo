"""Rechnet data/tables.json vor (auf dem Entwicklungsrechner rund 25 Minuten). Aufruf aus dem Demo-Ordner: python tools/make_grid.py"""

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import gan_constants as C  # noqa: E402
import gan_messung as M  # noqa: E402


def runden(wert):
    if isinstance(wert, float):
        return round(wert, 7) + 0.0
    if isinstance(wert, dict):
        return {k: runden(v) for k, v in wert.items()}
    if isinstance(wert, (list, tuple)):
        return [runden(v) for v in wert]
    return wert


def main():
    start = time.time()
    tabelle = {"erzeuger": M.erzeuger_hash(), "parameter": M.parameter(), "gegner": {}}
    s = M.spiel()
    tabelle["spielwert"] = [s.sitze[0].spielwert(), s.sitze[1].spielwert()]
    for art in C.GEGNER:
        eintrag = M.messe_gegner(art)
        eintrag["lagen"] = {}
        for a in C.A_STUFEN[1:]:
            eintrag["lagen"][f"{a:.2f}"] = M.messe_lagen(art, a)
            print(art, a, len(eintrag["lagen"][f"{a:.2f}"]), f"{time.time() - start:.0f} s", flush=True)
        tabelle["gegner"][art] = eintrag
    ziel = ROOT / "data" / "tables.json"
    ziel.parent.mkdir(exist_ok=True)
    ziel.write_text(json.dumps({**runden(tabelle), "parameter": tabelle["parameter"]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print("geschrieben", ziel, f"{time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
