"""Which files a gate policy's generated_paths may leave out unread.

A file left out is never read, screened or reviewed, so this is an allow rule: only documents, data and lock files.
Lock files are left out as an accepted risk: their sources and hashes decide what gets installed, which a rebuild or
a lock check covers. Anything else under a listed path is a contradiction a person must look at, and the gate refuses
it: source or a script by its suffix, a name with no suffix, a manifest that can run scripts, a name that sets up
installs, builds or tools, anything with a component that starts with a dot (tool, editor and workflow settings),
and (judged by the gate from the tree) an executable file. Names compare without case, as a case-insensitive checkout
loads them.
"""

from pathlib import PurePosixPath
import re

from .markdown_python import MARKDOWN_SUFFIXES

# Lock files by name. Detection proposes them as generated_paths, and as protected_paths.
LOCKFILES = frozenset({"poetry.lock", "uv.lock", "Pipfile.lock", "pdm.lock", "package-lock.json", "yarn.lock",
                       "pnpm-lock.yaml", "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock"})
# Files that steer how a project is built, tested or run, or how an agent works on it. Detection proposes them as
# protected_paths.
PROTECTED_CANDIDATES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "CODEOWNERS", "LICENSE", "SECURITY.md",
                        "pyproject.toml", "setup.cfg", "setup.py", "tox.ini", "noxfile.py", "Makefile", "package.json")
# Package and workspace manifests that can run commands beside those, with a suffix the rule would otherwise let
# through (Nx runs commands from project.json and nx.json).
_SCRIPT_MANIFESTS = ("composer.json", "deno.json", "project.json", "nx.json")
# Stems of the instruction files coding agents load from any folder, with or without a variant part such as .local
# or .override (CLAUDE.local.md, AGENTS.override.md). Not exhaustive: a folder that may hold another tool's file
# belongs in exact entries. Instruction files under a dot folder are refused by the dot rule.
AGENT_FILE_STEMS = ("agent", "agents", "claude", "gemini", "qwen", "crush", "warp")
_REFUSED_NAMES = frozenset(name.casefold() for name in (*PROTECTED_CANDIDATES, *_SCRIPT_MANIFESTS))
_LOCK_NAMES = frozenset(name.casefold() for name in LOCKFILES)
EXCLUDABLE_SUFFIXES = frozenset({*MARKDOWN_SUFFIXES, ".txt", ".rst", ".json", ".lock"})
# Document and data suffixes on names that decide what is installed, built or how a tool behaves. Matched against
# the whole casefolded file name.
_STEERING_NAMES = tuple(re.compile(pattern) for pattern in (
    r"[^/]*(requirements|constraints)[^/]*\.txt",  # pip requirements and constraints, such as dev-requirements.txt
    "(" + "|".join(AGENT_FILE_STEMS) + r")(\.[^/]*)?\.(md|markdown)",  # agent instructions and their variants
    r"cmakelists\.txt",  # a CMake build script
    r"[tj]sconfig[^/]*\.json",  # TypeScript and JavaScript compiler settings, including tsconfig.base.json
    r"[^/]*\.config\.json",  # tool settings such as babel.config.json
    r"[^/]*rc\.json",  # tool settings such as .eslintrc.json and babelrc.json
))


def _dotted(pure: PurePosixPath) -> bool:
    return any(part.startswith(".") for part in pure.parts)


def excludable(path: str) -> bool:
    """Whether a file under generated_paths may be left out unread, by its name alone."""
    pure = PurePosixPath(path)
    name = pure.name.casefold()
    if _dotted(pure) or name in _REFUSED_NAMES or any(pattern.fullmatch(name) for pattern in _STEERING_NAMES):
        return False
    return name in _LOCK_NAMES or pure.suffix.casefold() in EXCLUDABLE_SUFFIXES


def never_excludable(entry: str) -> bool:
    """Whether a generated_paths entry can never leave a file out: one with a component that starts with a dot, or an
    exact file the rule refuses by name. A directory prefix may hold both kinds, so the gate judges its files one by
    one."""
    return _dotted(PurePosixPath(entry)) or (not entry.endswith("/") and not excludable(entry))
