"""Each generator, run in a temporary copy of the repo, recreates the committed files exactly."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROOT

# script, inputs it reads, folders it writes
GENERATORS = {
    "evals/generators/generate_reviews.py": ([], ["data/reviews", "evals/answer_keys/reviews"]),
    "evals/generators/generate_metrics.py": ([], ["data/metrics", "evals/answer_keys/metrics"]),
    "evals/generators/generate_web_analytics.py": (["data/metrics"], ["data/web_analytics", "evals/answer_keys/web_analytics"]),
    "evals/generators/build_slack_export.py": ([], ["data/slack"]),
}


def committed_files(folder: str) -> dict[str, bytes]:
    """Generated files in a folder. READMEs and query files are written by hand, so they are skipped."""
    out = {}
    for path in (ROOT / folder).rglob("*"):
        if path.is_file() and path.name not in ("README.md", ".DS_Store") and "queries" not in path.parts:
            out[str(path.relative_to(ROOT))] = path.read_bytes()
    return out


@pytest.mark.parametrize("script", GENERATORS)
def test_generator_recreates_committed_files_exactly(script: str, tmp_path: Path) -> None:
    inputs, outputs = GENERATORS[script]
    (tmp_path / script).parent.mkdir(parents=True)
    shutil.copy(ROOT / script, tmp_path / script)
    for folder in inputs:
        shutil.copytree(ROOT / folder, tmp_path / folder)

    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    result = subprocess.run([sys.executable, "-I", str(tmp_path / script)], capture_output=True, text=True, env=env, timeout=60)
    assert result.returncode == 0, result.stderr

    expected = {}
    for folder in outputs:
        expected |= committed_files(folder)
    generated = {}
    for folder in outputs:
        for path in (tmp_path / folder).rglob("*"):
            if path.is_file():
                generated[str(path.relative_to(tmp_path))] = path.read_bytes()

    assert sorted(generated) == sorted(expected), "generator writes a different set of files"
    changed = [name for name in expected if generated[name] != expected[name]]
    assert not changed, f"files differ from the committed version: {changed}"
