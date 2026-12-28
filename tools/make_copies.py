"""Legt die wörtlichen Kopien aus der Wurzeldemo neu an (vdi_ wird zu gan_). Aufruf aus dem Demo-Ordner: python tools/make_copies.py

Kopien nicht von Hand ändern: tests/test_copies.py vergleicht sie mit dem Original."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "verdeckte-information-demo"
MODULES = ("games", "tree", "strategy", "seqform", "exact", "rng")
HEADER = "# Wörtliche Kopie von verdeckte-information-demo/vdi_{m}.py (nur das Modul-Präfix in den Importen geändert)\n"

for m in MODULES:
    text = (SOURCE / f"vdi_{m}.py").read_text(encoding="utf-8").replace("vdi_", "gan_")
    (ROOT / f"gan_{m}.py").write_text(HEADER.format(m=m) + text, encoding="utf-8", newline="\n")
    print(f"gan_{m}.py")
