"""Which files a gate policy's generated_paths may leave out unread.

A file left out is never read, screened or reviewed, so this is an allow rule: only documents, data and lock files,
which cannot run or steer a build by themselves. Anything else under a listed path, such as source or a script by its
suffix, a name with no suffix, a manifest that can run scripts, anything under .github/ and (judged by the gate from
the tree) an executable file, is a contradiction a person must look at: the gate refuses it.
"""

from pathlib import PurePosixPath

from .markdown_python import MARKDOWN_SUFFIXES

# Lock files by name. Detection proposes them as generated_paths, and as protected_paths.
LOCKFILES = frozenset({"poetry.lock", "uv.lock", "Pipfile.lock", "pdm.lock", "package-lock.json", "yarn.lock",
                       "pnpm-lock.yaml", "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock"})
# Files that steer how a project is built, tested or run, or how an agent works on it. Detection proposes them as
# protected_paths.
PROTECTED_CANDIDATES = ("AGENTS.md", "CLAUDE.md", "CODEOWNERS", "LICENSE", "SECURITY.md", "pyproject.toml",
                        "setup.cfg", "setup.py", "tox.ini", "noxfile.py", "Makefile", "package.json")
# Package manifests that can run scripts beside those, with a suffix the rule would otherwise let through.
_SCRIPT_MANIFESTS = frozenset({"composer.json", "deno.json"})
EXCLUDABLE_SUFFIXES = frozenset({*MARKDOWN_SUFFIXES, ".txt", ".rst", ".json", ".lock"})
_WORKFLOWS = ".github"


def excludable(path: str) -> bool:
    """Whether a file under generated_paths may be left out unread, by its name alone."""
    pure = PurePosixPath(path)
    if _WORKFLOWS in pure.parts or pure.name in PROTECTED_CANDIDATES or pure.name in _SCRIPT_MANIFESTS:
        return False
    return pure.name in LOCKFILES or pure.suffix.lower() in EXCLUDABLE_SUFFIXES


def never_excludable(entry: str) -> bool:
    """Whether a generated_paths entry can never leave a file out: one under .github/, or an exact file the rule
    refuses by name. A directory prefix may hold both kinds, so the gate judges its files one by one."""
    return _WORKFLOWS in PurePosixPath(entry).parts or (not entry.endswith("/") and not excludable(entry))
