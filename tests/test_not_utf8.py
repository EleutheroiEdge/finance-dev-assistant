"""A changed file that is not UTF-8 says what it looks like. Synthetic data only."""

import json
import subprocess

import pytest

from finassist.cli import main
from finassist.errors import not_utf8


@pytest.mark.parametrize(("data", "encoding"), [
    ("x = 1\n".encode("utf-16"), "utf16"),
    ("x = 1\n".encode("utf-16-le"), "utf16"),
    ("x = 1\n".encode("utf-16-be"), "utf16"),
    ("x = 1\n".encode("utf-32"), "utf32"),
    ('name = "café"\n'.encode("latin-1"), "legacy_8bit"),
    ("“quoted”\n".encode("cp1252"), "legacy_8bit"),
    (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xff", "binary"),
])
def test_the_encoding_detail_names_what_the_bytes_look_like(data, encoding):
    error = not_utf8("non_text_blob", data)
    assert (error.code, error.public_details) == ("non_text_blob", {"encoding": encoding})


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   check=True, capture_output=True)


def test_plan_names_the_encoding_and_both_ways_out(tmp_path, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    (repo / "calc.py").write_bytes("x = 1\n".encode("utf-16"))
    _git(repo, "add", "calc.py")
    _git(repo, "commit", "-q", "-m", "head")
    config = tmp_path / "finassist.json"
    config.write_text(json.dumps({"schema_version": 1, "allow_paths": ["calc.py"]}), encoding="utf-8")
    assert main(["--config", str(config), "plan", "--repo", str(repo), "--base", "HEAD~1", "--head", "HEAD",
                 "--output", str(tmp_path / "plan.json")]) == 2
    error = json.loads(capsys.readouterr().err.splitlines()[-1])
    assert (error["code"], error["encoding"]) == ("non_text_blob", "utf16")
    assert "skip-and-report" in error["hint"] and "UTF-8" in error["hint"]
