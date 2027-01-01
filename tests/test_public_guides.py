"""Public navigation, neutral review handoffs and portable host recipes."""

from html.parser import HTMLParser
from pathlib import Path
import re
import shlex
import subprocess
import sys
from urllib.parse import unquote, urlsplit

import comrak
import pytest

from finassist.integrations import export_kit

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "/EleutheroiEdge/finance-dev-assistant/"


class Targets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        self.targets.extend(value for key, value in attrs if key in {"href", "src"})

    handle_startendtag = handle_starttag


def targets(text):
    options = comrak.RenderOptions()
    options.unsafe_ = True
    parser = Targets()
    parser.feed(comrak.render_markdown(text, render_options=options))
    parser.close()
    return parser.targets


def repository_path(target, source):
    parsed = urlsplit(target)
    path = unquote(parsed.path)
    if parsed.netloc:
        prefixes = {
            "github.com": [REPOSITORY + "blob/main/", REPOSITORY + "tree/main/"],
            "raw.githubusercontent.com": [REPOSITORY + "main/"],
        }.get(parsed.hostname, [])
        prefix = next((prefix for prefix in prefixes if path.startswith(prefix)), None)
        return (ROOT / path[len(prefix):]).resolve() if prefix else None
    if parsed.scheme or not path:
        return None
    return (source.parent / path).resolve()


def assert_link_exists(target, source):
    path = repository_path(target, source)
    if path is not None:
        assert path.is_relative_to(ROOT) and path.exists(), (source.relative_to(ROOT), target)


def test_llms_convention_links_are_absolute_and_resolve():
    text = (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# finledgerpoli\n\n> ")
    links = targets(text)
    expected = {"README.md", "docs/agents.md", "docs/configuration.md", "schemas/finassist.schema.json",
                "docs/cli-contracts.md", "docs/providers.md", "docs/threat-model.md"}
    actual = set()
    for target in links:
        parsed = urlsplit(target)
        assert parsed.scheme == "https" and parsed.hostname == "github.com"
        path = repository_path(target, ROOT / "llms.txt")
        assert path is not None and path.is_file(), target
        actual.add(path.relative_to(ROOT).as_posix())
    assert expected <= actual


def test_user_guide_links_and_renamed_documents_resolve():
    for source in (ROOT / "docs").rglob("*.md"):
        for target in targets(source.read_text(encoding="utf-8")):
            assert_link_exists(target, source)
    for name in ["releasing.md", "repository-settings.md", "branch-protection-proposal.json"]:
        assert (ROOT / "docs/maintainers" / name).is_file()
    assert (ROOT / "docs/security-design.md").is_file()
    assert (ROOT / "docs/design-principles.md").is_file()
    assert not (ROOT / "docs/security-review.md").exists()
    assert not (ROOT / "docs/production-design.md").exists()
    # Public links must go straight to the canonical pages.
    for name in ["releasing.md", "repository-settings.md"]:
        assert not (ROOT / "docs" / name).exists()


def test_exported_guide_relative_links_resolve_inside_kit(tmp_path):
    destination = tmp_path / "kit"
    export_kit(destination)
    for source in destination.rglob("*.md"):
        for target in targets(source.read_text(encoding="utf-8")):
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            path = (source.parent / unquote(parsed.path)).resolve()
            assert path.is_relative_to(destination) and path.exists(), (source.relative_to(destination), target)


# Use only generic examples and rules here. Report the location without echoing the matched text.
WORDING = {
    "personal path": r"/(?:home|users)/[^/\r\n]+/|[a-z]:[\\/]+users[\\/]+[^\\/\r\n]+[\\/]+|/mnt/[a-z]/",
    "session link": (r"(?:https?://[^\s/]+/(?:[^\s/]+/)*sessions?[/_-]|claude\.ai/(?:code/session|chat/|share/)"
                     r"|chatgpt\.com/(?:c|share|codex/tasks)/|codex://threads/)"),
    "commit trailer": r"\b(?:Claude-Session|Co-Authored-By)\s*:",
    "review handoff": r"\b(?:ready for Claude|upstream owner|review[\s-]+rounds?|sub[\s-]?sessions?)\b",
    "unfinished copy": r"\b(?:final\s+draft|work\s+in\s+progress|WIP|TODO|FIXME)\b",
    "dated memo": r"^(?:#+\s*.*\b(?:memo|reviewed|dated)\b.*\b20\d{2}\b|Reviewed\s+\w+\s+\d{1,2},\s+20\d{2})",
}


def product_text_paths(root):
    # The root Action is optional. The shipped dashboard is built from the sources checked below.
    for name in ("README.md", "llms.txt", "AGENTS.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
                 ".github/pull_request_template.md", "dashboard/index.html"):
        yield root / name
    for pattern in ("action.yml", "docs/**/*.md", "src/finassist/**/*.py", "src/finassist/resources/**/*.md",
                    "src/finassist/resources/hints-*.json", "dashboard/src/**/*", "actions/**/*"):
        for path in sorted(root.glob(pattern)):
            if {"__pycache__", "node_modules"} & set(path.relative_to(root).parts):
                continue
            if path.name in {"package-lock.json", "pnpm-lock.yaml"} or path.suffix in {".lock", ".pyc"}:
                continue
            if path.name.startswith(".env") or path.suffix.lower() in {".png", ".jpg", ".ico", ".woff2"}:
                continue
            if path.is_file():
                yield path


def wording_problems(relative, text):
    if relative == "src/finassist/code_text.py":
        # The lowercase function name in the error detector's vocabulary is data, not a reminder.
        text = re.sub(r'^(_RAISES = frozenset\(\{[^{}]*?)"todo", ', r'\1', text, count=1, flags=re.M)
    for reason, pattern in WORDING.items():
        if match := re.search(pattern, text, re.I | re.M):
            line = 1 + text.count("\n", 0, match.start())
            yield f"{relative}:{line} ({reason})"


def test_product_text_has_no_internal_notes():
    problems = []
    for path in product_text_paths(ROOT):
        assert path.resolve().is_relative_to(ROOT) and not path.is_symlink(), path.relative_to(ROOT)
        problems.extend(wording_problems(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")))
    assert not problems, "\n".join(problems)


def test_product_text_selection(tmp_path):
    samples = {"action.yml", "actions/gate/action.yml", "actions/gate/run.py", "docs/topic/page.md",
               "src/finassist/cli/main.py", "src/finassist/resources/kit/page.md",
               "src/finassist/resources/hints-example.json", "dashboard/src/view/page.tsx"}
    excluded = {"dashboard/src/icon.png", "dashboard/dist/app.js",
                "src/finassist/resources/dashboard/assets/app.js",
                "actions/gate/pnpm-lock.yaml", "actions/gate/tools.lock", "actions/gate/__pycache__/run.pyc"}
    for name in samples | excluded:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    selected = {path.relative_to(tmp_path).as_posix() for path in product_text_paths(tmp_path)}
    assert selected == samples | {"README.md", "AGENTS.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
                                  ".github/pull_request_template.md", "llms.txt", "dashboard/index.html"}


@pytest.mark.parametrize("sample", [
    "/home/example/project", "/Users/example/file", r"D:\Users\example\file", "/mnt/d/project",
    "https://example.invalid/code/session_sample", "Claude-Session: example", "Co-Authored-By: example",
    "Ready for Claude", "upstream owner", "# Memo 2025", "Reviewed May 1, 2025",
    "https://claude.ai/chat/example", "codex://threads/example", "https://chatgpt.com/c/example",
    "review round 2", "sub-session", "Final draft", "work in\nprogress", "WIP", "TODO", "fixme",
])
def test_wording_flags_internal_text(sample):
    assert list(wording_problems("page.md", sample))


def test_detector_vocabulary_does_not_exempt_messages():
    path = "src/finassist/code_text.py"
    vocabulary = '_RAISES = frozenset({"missing", "todo", "unreachable"})'
    assert not list(wording_problems(path, vocabulary))
    assert list(wording_problems("another.py", vocabulary))
    assert list(wording_problems(path, vocabulary + '\nprint("todo")'))
    assert not list(wording_problems("page.md", "Claude Code, Codex, version 1.2, swipe, todos"))


def test_template_requests_a_revision_for_review():
    template = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
    assert "Ready for review at <full commit sha>" in template


@pytest.mark.parametrize("host,relative", [
    ("Claude Code", ".claude/skills/evidence-review"),
    ("Codex", ".agents/skills/evidence-review"),
    ("Cursor", ".cursor/skills/evidence-review"),
])
def test_agent_copy_recipes_are_portable_and_never_overwrite(tmp_path, host, relative):
    export_kit(tmp_path / "assistant-integration")
    existing_rules = tmp_path / "AGENTS.md"
    existing_rules.write_text("Synthetic governing policy\n", encoding="utf-8", newline="\n")
    document = (ROOT / "docs/agents.md").read_text(encoding="utf-8")
    section = document.split("### " + host + "\n", 1)[1].split("\n### ", 1)[0]
    command = re.search(r'```sh\n(python -c .+)\n```', section).group(1)
    argv = shlex.split(command)
    argv[0] = sys.executable
    subprocess.run(argv, cwd=tmp_path, check=True, shell=False, capture_output=True)
    installed = tmp_path / relative / "SKILL.md"
    assert installed.read_bytes() == (ROOT / "skills/evidence-review/SKILL.md").read_bytes()
    installed.write_text("Existing reviewed skill\n", encoding="utf-8", newline="\n")
    repeated = subprocess.run(argv, cwd=tmp_path, check=False, shell=False, capture_output=True)
    assert repeated.returncode != 0
    assert installed.read_text(encoding="utf-8") == "Existing reviewed skill\n"
    assert existing_rules.read_text(encoding="utf-8") == "Synthetic governing policy\n"
