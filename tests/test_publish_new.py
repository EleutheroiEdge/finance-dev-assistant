"""Outputs on a file system without hard links are still published whole and never replace a file. Synthetic data only."""

import errno
import json
import os
from pathlib import Path

import pytest

from finassist.errors import AssistantError
from finassist.platform_support import publish_new
from finassist.security import write_private


@pytest.fixture
def no_hard_links(monkeypatch):
    def refuse(self, target):
        raise PermissionError(errno.EPERM, "Operation not permitted")

    monkeypatch.setattr(Path, "hardlink_to", refuse)


def test_an_output_is_written_where_hard_links_are_refused(tmp_path, no_hard_links):
    target = tmp_path / "out" / "report.json"
    write_private(target, b'{"status": "passed"}\n')
    assert json.loads(target.read_bytes()) == {"status": "passed"}
    assert sorted(p.name for p in target.parent.iterdir()) == ["report.json"]


def test_an_existing_output_is_still_never_replaced(tmp_path, no_hard_links):
    target = tmp_path / "report.json"
    target.write_bytes(b"first\n")
    with pytest.raises(AssistantError, match="^output_exists$"):
        write_private(target, b"second\n")
    assert target.read_bytes() == b"first\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["report.json"]


def test_a_copy_that_fails_leaves_no_partial_output(tmp_path, no_hard_links, monkeypatch):
    if __import__("os").name == "nt":
        pytest.skip("Windows publishes by rename, which has no partial state")
    source = tmp_path / ".write-source"
    source.write_bytes(b"data\n")
    target = tmp_path / "report.json"

    def broken(source_stream, target_stream, *args, **kwargs):
        target_stream.write(b"da")
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr("finassist.platform_support.shutil.copyfileobj", broken)
    with pytest.raises(OSError):
        publish_new(source, target, "output_exists")
    assert not target.exists()


def test_with_hard_links_the_output_is_published_as_before(tmp_path):
    target = tmp_path / "report.json"
    write_private(target, b"data\n")
    assert target.read_bytes() == b"data\n"
    with pytest.raises(AssistantError, match="^output_exists$"):
        write_private(target, b"other\n")


@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="counts open descriptors through /proc")
def test_a_copy_whose_source_cannot_be_opened_closes_its_descriptor(tmp_path, no_hard_links):
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(FileNotFoundError):
        publish_new(tmp_path / "missing-temporary", tmp_path / "report.json", "output_exists")
    assert len(os.listdir("/proc/self/fd")) == before
    assert not (tmp_path / "report.json").exists()
