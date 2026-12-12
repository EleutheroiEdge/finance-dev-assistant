"""Portable text, executable and private-state conventions."""

import os
from pathlib import Path, PureWindowsPath
import shutil
import stat
import sys

from .errors import AssistantError


# Literal codes, so each one can be found in the source and has its own hint.
_MISSING = {
    "git": "git_executable_missing",
    "gh": "gh_executable_missing",
    "docker": "docker_executable_missing",
    "podman": "podman_executable_missing",
    "ps": "ps_executable_missing",
}


_WINDOWS_SUFFIXES = (".COM", ".EXE", ".BAT", ".CMD")


def is_program(path: Path, *, windows: bool | None = None) -> bool:
    """Whether path is a file the system would start. One that can't be read is not, whatever the reason."""
    windows = os.name == "nt" if windows is None else windows
    try:
        # Windows has no executable bit: the suffix is what makes a file a program there.
        return stat.S_ISREG(os.stat(path).st_mode) and (windows or os.access(path, os.X_OK))
    except (OSError, ValueError):
        return False


def locate_tool(name: str, environment=None, *, windows: bool | None = None) -> str | None:
    """The first absolute PATH entry that holds the program, or None.

    The current directory is searched only if PATH names it in full. An empty or relative entry is
    skipped, and so is the search of the current directory that Windows, and ``shutil.which`` on
    Windows, add by themselves. A checkout under review can hold a file named like a tool: it must
    never be the program that reads that checkout.
    """
    environment = os.environ if environment is None else environment
    windows = os.name == "nt" if windows is None else windows
    suffixes = [""]
    if windows:
        suffixes = [item for item in environment.get("PATHEXT", "").split(";") if item] or list(_WINDOWS_SUFFIXES)
        if PureWindowsPath(name).suffix.upper() in {item.upper() for item in suffixes}:
            suffixes = [""]  # "pwsh.exe" already names its file, as for Windows itself
    for entry in environment.get("PATH", os.defpath).split(";" if windows else os.pathsep):
        directory = Path(entry.strip('"') if windows else entry)
        if not entry or not directory.is_absolute():
            continue
        for suffix in suffixes:
            candidate = directory / (name + suffix)
            if is_program(candidate, windows=windows):
                return str(candidate)
    return None


def find_tool(name: str) -> str:
    if name not in _MISSING:
        raise AssistantError("unsupported_tool")
    executable = locate_tool(name)
    if executable is None:
        raise AssistantError(_MISSING[name])
    # Batch shims can invoke a command interpreter despite shell=False.
    if Path(executable).suffix.lower() in {".cmd", ".bat"}:
        raise AssistantError("batch_tool_not_supported")
    return executable


def read_utf8(path) -> str:
    """Universal-newline input; source blob hashes still use original Git bytes."""
    with path.open("r", encoding="utf-8", newline=None) as stream:
        return stream.read()


def canonical_system_path(path: Path) -> Path:
    """Accept only macOS's fixed OS aliases, never arbitrary user symlinks."""
    parts = []
    for part in path.parts:
        if part == ".." and parts and parts[-1] not in {path.anchor, ".."}:
            parts.pop()
        elif part == ".." and path.is_absolute() and parts == [path.anchor]:
            continue
        else:
            parts.append(part)
    path = Path(*parts)
    if sys.platform == "darwin" and len(path.parts) > 1 and path.parts[1] in {"var", "tmp", "etc"}:
        alias = Path("/") / path.parts[1]
        expected = Path("/private") / path.parts[1]
        if alias.is_symlink() and alias.resolve() == expected:
            return expected.joinpath(*path.parts[2:])
    return path


def clean_environment() -> dict[str, str]:
    names = ("PATH", "SYSTEMROOT", "SystemRoot", "WINDIR", "TEMP", "TMP")
    result = {name: os.environ[name] for name in names if name in os.environ}
    result.setdefault("PATH", os.defpath)
    result.update(LANG="C.UTF-8", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    return result


# Ignores the directory it sits in, and itself, so `git status` stays clean.
STATE_IGNORE = b"# Written by finassist: its private state stays out of Git.\n*\n"


def ignore_state_directory(directory: Path, *, created: bool) -> None:
    """Keep finassist's state directory out of Git without editing the project's ignore files.

    Writes a `.gitignore` holding `*` inside the directory: only into a directory finassist has
    just created or one named `.finassist`, and never over an existing file or link. A directory
    the user chose that already existed, such as a repository root, is left alone.
    """
    from .security import regular_path

    if not (created or directory.name == ".finassist"):
        return
    try:
        # A link or reparse point at the file or any parent is refused before the open: Windows has no
        # O_NOFOLLOW, and O_EXCL alone does not stop it following a dangling link there.
        target = regular_path(directory / ".gitignore")
    except AssistantError:
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(target, flags, 0o644)
    except OSError:
        # Present already (kept as it is), or not writable: the state itself still works.
        return
    closed = False
    try:
        data = STATE_IGNORE
        while data:
            data = data[os.write(fd, data):]
        # The descriptor is released even when close itself fails, so it is never closed twice.
        closed = True
        os.close(fd)
    except OSError:
        # Never leave a partial file behind: a later run would find it and keep it.
        if not closed:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            target.unlink()
        except OSError:
            pass


def make_state_directory(directory: Path) -> bool:
    """Create the state directory owner-only; True only when this call created it."""
    try:
        directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError:
        # An existing drive, share or mount root can refuse mkdir with another error than
        # FileExistsError (Windows: access denied); an existing directory is still fine, as with
        # mkdir(exist_ok=True).
        if not directory.is_dir():
            raise
        return False
    return True


def executable_modes_supported() -> bool:
    return os.name == "posix"


def private_state_protection() -> str:
    return (
        "POSIX owner-only modes"
        if os.name == "posix"
        else "Windows inherited ACLs: use a private user directory and review access"
    )


def container_environment(backend: str) -> dict[str, str]:
    """Host CLI selectors only. Candidate container variables are literal argv."""
    names = ["HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "SSH_AUTH_SOCK"]
    if backend == "docker":
        names += ["DOCKER_CONFIG", "DOCKER_CONTEXT", "DOCKER_HOST", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH"]
    else:
        names += [
            "XDG_DATA_HOME",
            "XDG_CONFIG_HOME",
            "XDG_RUNTIME_DIR",
            "CONTAINER_HOST",
            "CONTAINER_CONNECTION",
            "CONTAINERS_CONF",
            "CONTAINERS_STORAGE_CONF",
        ]
    environment = clean_environment()
    environment.update({name: os.environ[name] for name in names if name in os.environ})
    environment.setdefault("HOME", str(Path.home()))
    if backend == "docker":
        environment.setdefault("DOCKER_CONFIG", str(Path(environment["HOME"]) / ".docker"))
    return environment


def tool_present(name: str) -> bool:
    try:
        find_tool(name)
        return True
    except AssistantError:
        return False


def publish_new(temporary: Path, destination: Path, exists_code: str) -> None:
    """Make the finished file `temporary` appear at `destination`, never replacing a file already there.

    A hard link does it whole and at once. A file system without hard links (exFAT, some shared and network
    folders) gets the same guarantee another way: on Windows a rename, which refuses an existing name, and
    elsewhere a copy into a file only this call can have created, removed again if the copy fails.

    The caller makes `temporary` in the destination's folder, closes it, and removes it afterwards with
    `unlink(missing_ok=True)`: the Windows rename needs one volume and no open handle, and takes the file away.
    """
    try:
        destination.hardlink_to(temporary)
        return
    except FileExistsError as exc:
        raise AssistantError(exists_code) from exc
    except OSError:
        pass  # No hard links here; an unwritable folder fails again below, with its own error.
    if os.name == "nt":
        try:
            os.rename(temporary, destination)
        except FileExistsError as exc:
            raise AssistantError(exists_code) from exc
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(destination, flags, 0o600)
    except FileExistsError as exc:
        raise AssistantError(exists_code) from exc
    try:
        # The descriptor is wrapped first, so it is closed even when the temporary cannot be opened.
        with os.fdopen(descriptor, "wb") as stream, open(temporary, "rb") as source:
            shutil.copyfileobj(source, stream)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
