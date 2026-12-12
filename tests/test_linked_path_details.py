"""linked_path says which kind of link was found and how far above the named path. Synthetic data only."""

import errno
import json
import os
from pathlib import Path
import subprocess

import pytest

from finassist.cli import main
from finassist.errors import AssistantError
from finassist.platform_support import publish_new
from finassist.security import regular_path


def _symlink_or_skip(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("this platform does not let the test create a symbolic link")


def test_a_linked_folder_two_levels_up_is_named_by_type_and_distance(tmp_path):
    real = tmp_path / "real"
    (real / "inner").mkdir(parents=True)
    _symlink_or_skip(tmp_path / "linked", real)
    with pytest.raises(AssistantError) as raised:
        regular_path(tmp_path / "linked" / "inner" / "report.json")
    assert raised.value.code == "linked_path"
    assert raised.value.public_details == {"link_type": "symbolic_link", "levels_above": 2}
    assert raised.value.local_details == {"linked_path": str(tmp_path / "linked")}


def test_the_named_path_itself_is_level_zero(tmp_path):
    (tmp_path / "real.json").write_text("{}", encoding="utf-8")
    try:
        (tmp_path / "link.json").symlink_to(tmp_path / "real.json")
    except OSError:
        pytest.skip("this platform does not let the test create a symbolic link")
    with pytest.raises(AssistantError) as raised:
        regular_path(tmp_path / "link.json")
    assert raised.value.public_details["levels_above"] == 0


@pytest.mark.skipif(os.name != "nt", reason="junctions are a Windows feature")
def test_a_junction_is_named_as_a_junction_or_reparse_point(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(tmp_path / "junction"), str(real)], check=True,
                   capture_output=True)
    with pytest.raises(AssistantError) as raised:
        regular_path(tmp_path / "junction" / "report.json")
    assert raised.value.public_details == {"link_type": "junction_or_reparse_point", "levels_above": 1}


def test_the_cli_prints_the_kind_and_distance_but_not_the_path_outside_local_commands(tmp_path, capsys):
    real = tmp_path / "real"
    real.mkdir()
    _symlink_or_skip(tmp_path / "linked", real)
    (real / "finassist.json").write_text("{}", encoding="utf-8")
    assert main(["--config", str(tmp_path / "linked" / "finassist.json"), "doctor"]) == 2
    error = json.loads(capsys.readouterr().err.splitlines()[-1])
    assert (error["code"], error["link_type"], error["levels_above"]) == ("linked_path", "symbolic_link", 1)
    assert "local" not in error and str(tmp_path) not in json.dumps(error)
    assert "OneDrive" in error["hint"]


@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="counts open descriptors through /proc")
def test_a_copy_whose_source_cannot_be_opened_closes_its_descriptor(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "hardlink_to", lambda self, target: (_ for _ in ()).throw(
        PermissionError(errno.EPERM, "Operation not permitted")))
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(FileNotFoundError):
        publish_new(tmp_path / "missing-temporary", tmp_path / "report.json", "output_exists")
    assert len(os.listdir("/proc/self/fd")) == before
    assert not (tmp_path / "report.json").exists()
