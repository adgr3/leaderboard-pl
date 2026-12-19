import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_strona_space_ranking_i_zakladka_instruct():
    node = shutil.which("node")
    if not node:
        pytest.skip("brak Node - kontrola hf/space pominięta")
    r = subprocess.run([node, str(ROOT / "tests" / "space_check.mjs")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
