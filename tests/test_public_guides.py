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

from finassist.generated_files import LOCKFILES
from finassist.guides import guide_text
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


def test_gate_profile_anchor_links_to_the_offline_checklist_guide():
    gate = guide_text("pre-merge-gate")
    heading = "\n## Project-owned review profiles\n"
    assert gate.count(heading) == 1
    section = gate.split(heading)[1].split("\n## ", 1)[0]
    assert "review-profiles.md" in targets(section)
    profiles = guide_text("review-profiles")
    for field in ("profile_text", "profile_path", "profile_sha256"):
        assert field in profiles and field not in section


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
    "personal path": (r"(?<![\w./\\-])(?:file://(?:/(?=[a-z]:))?)?(?:/(?:home|users)/[^/\\\r\n{}<>:?#]+/"
                      r"|[a-z]:[\\/]+users[\\/]+[^\\/\r\n]+[\\/]+|/mnt/[a-z]/)"),
    "session link": (r"(?:https?://[^\s/]+/(?:[^\s/]+/)*sessions?[/_-]|claude\.ai/(?:code/session|chat/|share/)"
                     r"|chatgpt\.com/(?:c|share|codex/tasks)/|codex://threads/)"),
    "commit trailer": r"\b(?:Claude-Session|Co-Authored-By)\s*:",
    "review handoff": r"\b(?:ready for Claude|upstream owner|review[\s-]+rounds?|sub[\s-]?sessions?)\b",
    "unfinished copy": r"\b(?:final\s+draft|work\s+in\s+progress|WIP|TODO|FIXME)\b",
    "dated memo": (r"^(?:#(?=[^\r\n]*\b20\d{2}\b)[^\r\n]*\b(?:memo|reviewed|dated)\b"
                   r"|Reviewed[ \t]+\w+[ \t]+\d{1,2},[ \t]+20\d{2})"),
}


def product_paths(root):
    for name in ("README.md", "llms.txt", "AGENTS.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
                 ".github/pull_request_template.md", "dashboard/index.html", "pyproject.toml"):
        yield root / name
    # Resources include Python templates. Check them once, and scan the dashboard at source.
    patterns = ("action.yml", "docs/**/*.md", "src/finassist/**/*.py", "src/finassist/resources/**/*",
                "examples/**/*", "dashboard/src/**/*", "actions/**/*")
    for path in sorted({path for pattern in patterns for path in root.glob(pattern)}):
        parts = path.relative_to(root).parts
        if parts[:4] == ("src", "finassist", "resources", "dashboard"):
            continue
        if {"__pycache__", "node_modules", ".git"} & set(parts) or any(part.startswith(".env") for part in parts):
            continue
        if path.name in LOCKFILES or path.name in {".DS_Store", "Thumbs.db"} or path.suffix == ".lock":
            continue
        if path.is_file():
            yield path


def wording_problems(relative, text):
    if relative == "src/finassist/code_text.py":
        # The lowercase function name in the error detector's vocabulary is data, not a reminder.
        text = re.sub(r'^(_RAISES = frozenset\(\{[^{}]*?)"todo", ', r'\1', text, count=1, flags=re.M)
    for reason, pattern in WORDING.items():
        line, offset = 1, 0
        for match in re.finditer(pattern, text, re.I | re.M):
            line += text.count("\n", offset, match.start())
            offset = match.start()
            yield f"{relative}:{line} ({reason})"


def product_text(root, paths, *, known_binary=frozenset()):
    # Inspect the whole file. A suffix cannot distinguish an image from a text fixture.
    binary = set()
    for path in paths:
        relative = path.relative_to(root).as_posix()
        assert path.resolve().is_relative_to(root) and not path.is_symlink(), relative
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = None
        if text is None or "\0" in text:
            binary.add(relative)
        else:
            yield relative, text
    # A new binary or a former binary that became text needs an explicit decision.
    assert binary == known_binary, f"Review binary paths: {sorted(binary ^ known_binary)}"


def test_product_text_has_no_internal_notes():
    problems = []
    for relative, text in product_text(ROOT, product_paths(ROOT)):
        problems.extend(wording_problems(relative, text))
    assert not problems, "\n".join(problems)


def test_product_text_checks_content_and_accounts_for_every_binary(tmp_path):
    samples = {
        "example.wasm": b"\x00asm\x01\x00\x00\x00",
        "example.zip": b"PK\x03\x04\xff",
        "example.pdf": b"%PDF-" + b"x" * 8192 + b"\xff",
        "example.db": b"SQLite format 3\x00",
        "notes.PNG": "Café\r\nTODO".encode(),
    }
    paths = []
    for name, data in samples.items():
        path = tmp_path / name
        path.write_bytes(data)
        paths.append(path)
    known = {"example.wasm", "example.zip", "example.pdf", "example.db"}
    texts = list(product_text(tmp_path, paths, known_binary=known))
    assert texts == [("notes.PNG", "Café\nTODO")]
    assert list(wording_problems(*texts[0])) == ["notes.PNG:2 (unfinished copy)"]
    with pytest.raises(AssertionError, match="binary"):
        list(product_text(tmp_path, paths))
    paths[0].write_text("now text", encoding="utf-8")
    with pytest.raises(AssertionError, match="binary"):
        list(product_text(tmp_path, paths, known_binary=known))


def test_product_text_selection(tmp_path):
    samples = {"pyproject.toml", "examples/nested/check.json", "examples/policy.yaml",
               "src/finassist/resources/kit/config.toml", "src/finassist/resources/example.yml",
               "src/finassist/resources/knowledge/topic/pack.json", "src/finassist/resources/sample.py",
               "dashboard/src/mark.svg", "dashboard/src/icon.png", "action.yml", "actions/gate/action.yml",
               "actions/gate/run.py", "docs/topic/page.md", "src/finassist/cli/main.py", "dashboard/src/view/page.tsx",
               "src/finassist/resources/kit/page.md", "src/finassist/resources/hints-example.json"}
    excluded = {"dashboard/dist/app.js", "src/finassist/resources/dashboard/assets/app.js",
                "actions/gate/pnpm-lock.yaml", "actions/gate/tools.lock", "actions/gate/__pycache__/run.pyc"}
    excluded.update({"actions/gate/.DS_Store", "examples/Thumbs.db",
                     "actions/gate/node_modules/lib/external.js", "src/finassist/resources/dashboard/manifest.json"})
    samples.update(f"{folder}/asset.{ext}" for folder in ("dashboard/src", "actions/gate")
                   for ext in ("webp", "gif", "jpeg", "woff", "woff2", "ttf", "otf", "PNG"))
    for name in samples | excluded:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic text", encoding="utf-8")
    paths = list(product_paths(tmp_path))
    assert len(paths) == len(set(paths))
    selected = {path.relative_to(tmp_path).as_posix() for path in paths}
    assert selected == samples | {"README.md", "AGENTS.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
                                  ".github/pull_request_template.md", "llms.txt", "dashboard/index.html"}


@pytest.mark.parametrize("sample", [
    "/home/example/project", "/Users/example/file", r"D:\Users\example\file", "/mnt/d/project",
    "https://example.invalid/code/session_sample", "Claude-Session: example", "Co-Authored-By: example",
    "Ready for Claude", "upstream owner", "# Memo 2025", "Reviewed May 1, 2025",
    "## 2025-04-01 Memo", "# 2025 Reviewed", "### 2025 Dated notes",
    "see '/Users/example/file'", "file:///Users/example/file", "file:///D:/Users/example/file",
    "folder=/home/example/path",
    "https://claude.ai/chat/example", "codex://threads/example", "https://chatgpt.com/c/example",
    "review round 2", "sub-session", "Final draft", "work in\nprogress", "WIP", "TODO", "fixme",
])
def test_wording_flags_internal_text(sample):
    assert list(wording_problems("page.md", sample))


@pytest.mark.parametrize("sample", [
    "/users/{id}/profile", "GET /users/:id/profile", "/users/<id>/profile",
    "https://example.invalid/users/example/profile", "api/users/example/profile",
    "https://example.invalid/mnt/d/docs", "/docs/home/example/guide",
    "# Memo\nUpdated 2025", "## 2025\nReviewed elsewhere",
])
def test_wording_allows_routes_and_unrelated_dates(sample):
    assert not list(wording_problems("page.md", sample))


def test_wording_reports_every_occurrence_without_echoing_the_text():
    text = "TODO and FIXME\n\nwork in\nprogress\nWIP\n# 2025 Memo\n# Memo 2026"
    assert list(wording_problems("page.md", text)) == [
        "page.md:1 (unfinished copy)", "page.md:1 (unfinished copy)",
        "page.md:3 (unfinished copy)", "page.md:5 (unfinished copy)",
        "page.md:6 (dated memo)", "page.md:7 (dated memo)",
    ]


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
