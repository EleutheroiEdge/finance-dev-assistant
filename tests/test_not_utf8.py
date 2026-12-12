"""A changed file that is not UTF-8 says what it looks like. Synthetic data only."""

import json
import subprocess

import pytest

from finassist.cli import main
from finassist.config import Config
from finassist.errors import AssistantError
from finassist.workspace import export_snapshot
from finassist.errors import not_utf8


@pytest.mark.parametrize(("data", "encoding"), [
    ("x = 1\n".encode("utf-16"), "utf16"),
    ("x = 1\n".encode("utf-16-le"), "utf16"),
    ("x = 1\n".encode("utf-16-be"), "utf16"),
    ("caf\u00e9 = 1\n".encode("utf-16-le"), "utf16"),
    ("x = '\u65e5\u672c'\n".encode("utf-16-le"), "utf16"),
    (b"\x00\x00\x01\x02" * 16, "binary"),
    (b"\x01\x00\x00\x02" * 16, "binary"),
    ("caf\u00e9 = '\u65e5'\n".encode("utf-16-be"), "utf16"),
    (b"\x01\x00\x00\x00\x00\x00\x02\x00" * 8, "binary"),  # One lane all zero, the other half zero.
    ("x = 1\n".encode("utf-16-le")[:-1], "binary"),  # Odd length: not whole UTF-16.
    (("x = 1\n" * 700).encode("utf-16-le")[:-1], "binary"),  # Odd, and longer than the part that is examined.
    ("x = 1\n".encode("utf-32"), "utf32"),
    (b"\x00\x00\xfe\xff" + "x = 1\n".encode("utf-32-be"), "utf32"),
    ("x = 1\n".encode("utf-32-le"), "utf32"),
    ("x = 1\n".encode("utf-32-be"), "utf32"),
    (b"\xe9", "legacy_8bit"),
    (b"\x00" * 512, "binary"),
    (b"\x00" * 4096 + b"\x89PNG\xff", "binary"),
    (b"\x00\x00\x00\x00" + "x = 1\n".encode("utf-32-le"), "binary"),
    (b"\xe9\x00", "binary"),
    (b"\x00\xe9\x00", "binary"),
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


def test_the_check_snapshot_names_the_encoding(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    _git(repo, "init", "-q")
    (repo / "src" / "calc.py").write_bytes('name = "café"\n'.encode("latin-1"))
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "head")
    with pytest.raises(AssistantError) as raised:
        export_snapshot(repo, "HEAD", tmp_path / "snapshot", Config(allow_paths=("src/",)))
    assert (raised.value.code, raised.value.public_details) == ("snapshot_non_text_blob", {"encoding": "legacy_8bit"})


def test_a_placeholder_enrolment_names_the_encoding(tmp_path):
    pytest.importorskip("yaml")
    from finassist.placeholder_occurrences import enroll

    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "settings.yaml").write_bytes("token: placeholder\n".encode("utf-16"))
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "head")
    with pytest.raises(AssistantError) as raised:
        enroll(repo, "HEAD", "settings.yaml", 1)
    assert (raised.value.code, raised.value.public_details) == ("non_text_blob", {"encoding": "utf16"})
