import hashlib
import json
import random
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WYNIKI = ROOT / "wyniki"
RAW = "https://raw.githubusercontent.com/{repo}/{commit}/{path}"
GITHUB_REPOS = {"slayerlabs/benchmarks-fabryka-ai", "adgr3/tokenizatorex"}


def github_records():
    recs = []
    for p in sorted(WYNIKI.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        src = d.get("source") or {}
        if (
            src.get("repo") in GITHUB_REPOS
            and src.get("commit")
            and src.get("path")
            and src.get("sha256")
        ):
            recs.append((p.name, src))
    return recs


@pytest.mark.network
def test_source_sha_matches_github():
    recs = github_records()
    assert recs, "no records with a GitHub source"
    sample = random.Random(604).sample(recs, min(20, len(recs)))
    for name, src in sample:
        url = RAW.format(repo=src["repo"], commit=src["commit"], path=src["path"])
        with urllib.request.urlopen(url, timeout=60) as resp:
            data = resp.read().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == src["sha256"], (name, url)
