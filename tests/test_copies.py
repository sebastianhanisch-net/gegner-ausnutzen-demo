"""Die kopierten Module sind wörtlich die der Wurzeldemo (nur vdi_ wird zu gan_). Liegt das Original nicht daneben (CI), wird übersprungen."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "verdeckte-information-demo"
MODULES = ("games", "tree", "strategy", "seqform", "exact", "rng")


@pytest.mark.parametrize("modul", MODULES)
def test_copy_is_verbatim_apart_from_the_prefix(modul):
    mine = (ROOT / f"gan_{modul}.py").read_text(encoding="utf-8").splitlines()
    assert mine[0] == f"# Wörtliche Kopie von verdeckte-information-demo/vdi_{modul}.py (nur das Modul-Präfix in den Importen geändert)"
    original = SOURCE / f"vdi_{modul}.py"
    if not original.exists():
        pytest.skip("Original liegt nicht im Portfolio-Ordner")
    assert mine[1:] == original.read_text(encoding="utf-8").replace("vdi_", "gan_").splitlines()
