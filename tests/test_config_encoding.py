"""A configuration in another encoding than UTF-8 is named, and a UTF-8 byte-order mark is accepted. Synthetic data only."""

import codecs
import json
from pathlib import Path

import pytest

from finassist.cli import main
from finassist.config import load_config
from finassist.config_compat import apply_config_migration, preview_config_migration
from finassist.errors import AssistantError

DOCUMENT = {"max_file_bytes": 40_000, "allow_paths": ["src/"]}


def test_a_utf8_byte_order_mark_is_accepted(tmp_path):
    path = tmp_path / "finassist.json"
    path.write_bytes(codecs.BOM_UTF8 + json.dumps(DOCUMENT).encode())
    config = load_config(path)
    assert (config.max_file_bytes, config.allow_paths) == (40_000, ("src/",))


def test_the_same_bytes_given_as_content_are_accepted_too():
    assert load_config(content=codecs.BOM_UTF8 + json.dumps(DOCUMENT).encode()).max_file_bytes == 40_000


@pytest.mark.parametrize("encoded", [
    codecs.BOM_UTF16_LE + json.dumps(DOCUMENT).encode("utf-16-le"),  # Windows PowerShell 5.1 `>`
    codecs.BOM_UTF16_BE + json.dumps(DOCUMENT).encode("utf-16-be"),
    json.dumps({"profile": "café"}, ensure_ascii=False).encode("latin-1"),
])
def test_another_encoding_is_named_with_its_own_code(tmp_path, encoded, capsys):
    path = tmp_path / "finassist.json"
    path.write_bytes(encoded)
    with pytest.raises(AssistantError, match="^config_not_utf8$"):
        load_config(path)
    assert main(["--config", str(path), "doctor"]) != 0
    error = json.loads(capsys.readouterr().err.splitlines()[-1])
    assert error["code"] == "config_not_utf8" and "Set-Content -Encoding utf8" in error["hint"]


@pytest.mark.parametrize("content", [b"{", codecs.BOM_UTF8 + b"[]", codecs.BOM_UTF8 + codecs.BOM_UTF8 + b"{}"])
def test_text_that_is_utf8_but_not_a_json_object_stays_invalid_config(content):
    # Only one mark is taken off: a second one is text, and JSON refuses it.
    with pytest.raises(AssistantError, match="^invalid_config$"):
        load_config(content=content)


def _with_profile_file(tmp_path, encoded):
    (tmp_path / "profiles.json").write_bytes(encoded)
    path = tmp_path / "finassist.json"
    path.write_text(json.dumps({"profile_files": ["profiles.json"], "profile": "desk"}), encoding="utf-8")
    return path


PROFILES = {"desk": ["Totals are checked."]}


def test_a_profile_file_with_a_utf8_byte_order_mark_is_read(tmp_path):
    path = _with_profile_file(tmp_path, codecs.BOM_UTF8 + json.dumps(PROFILES).encode())
    assert load_config(path).profile == "desk"


def test_a_profile_file_in_another_encoding_is_named(tmp_path):
    path = _with_profile_file(tmp_path, codecs.BOM_UTF16_LE + json.dumps(PROFILES).encode("utf-16-le"))
    with pytest.raises(AssistantError, match="^config_not_utf8$"):
        load_config(path)


def test_a_marked_configuration_previews_as_unchanged_and_is_not_written(tmp_path):
    path = tmp_path / "finassist.json"
    before = codecs.BOM_UTF8 + b'{"profile": "general"}\n'
    path.write_bytes(before)
    plan = preview_config_migration(path)
    assert not plan.report()["changed"] and plan.diff == ""
    assert apply_config_migration(plan)["written"] is False and path.read_bytes() == before


def test_a_marked_configuration_with_a_rename_is_migrated_and_backed_up(tmp_path, monkeypatch):
    from finassist.config_compat import DEPRECATED_OPTIONS, DeprecatedOption

    monkeypatch.setitem(DEPRECATED_OPTIONS, "old_profile", DeprecatedOption("profile", "0.5.0", "0.7.0"))
    path = tmp_path / "finassist.json"
    before = codecs.BOM_UTF8 + b'{"old_profile": "general"}\n'
    path.write_bytes(before)
    plan = preview_config_migration(path)
    assert plan.report()["changed"] and '"profile"' in plan.diff and "\ufeff" not in plan.diff
    result = apply_config_migration(plan)
    assert result["written"] and json.loads(path.read_bytes()) == {"profile": "general"}
    assert Path(result["backup"]).read_bytes() == before
