"""Gemeinsame Vorbereitung: Demo-Ordner in den Suchpfad, ein BLAS-Thread, gemeinsame Zwischenstände."""

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

import gan_evaluation as ev  # noqa: E402
import gan_messung as M  # noqa: E402


@pytest.fixture(scope="session")
def spiel():
    return M.spiel()


@pytest.fixture(scope="session")
def lagen_je_gegner():
    return {art: M.gegnerlage(art) for art in ("erhoeher", "mitgeher", "zufall")}


@pytest.fixture(scope="session")
def tab():
    return ev.tabelle()
