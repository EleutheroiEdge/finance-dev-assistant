"""Generate code proposals as data; applying them is an independent operator action."""

from pathlib import Path

import jsonschema

from .config import Config
from .errors import AssistantError
from .forbidden_tokens import screen_text
from .hidden_text import Waiting, render_controls
from .knowledge_review import knowledge_instructions
from .patching import patch_paths
from .ledger import Ledger
from .providers import reply_json
from .review import call_model
from .security import canonical, check_output_document, digest

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["head", "patch", "summary"],
    "properties": {
        "head": {"type": "string"},
        "patch": {"type": "string", "maxLength": 120000},
        "summary": {"type": "string", "minLength": 1, "maxLength": 4000},
    },
}


def propose(
    packet: dict,
    config: Config,
    ledger_path: Path,
    *,
    network_approved: bool,
    approved_packet_hash: str,
    transport=None,
    token_guard=None,
    repo: Path | None = None,
) -> dict:
    system = knowledge_instructions(config.instructions(), packet) + (
        "\nPropose the smallest corrective unified Git patch for concrete defects. "
        "Do not change policy, credentials, deployment, permissions or protected paths. "
        "Do not execute commands. Use only supplied paths and the exact head. "
        "Return head, patch and summary. Do not invent extra requirements."
    )
    result, reservation = call_model(
        packet,
        config,
        ledger_path,
        SCHEMA,
        system,
        network_approved=network_approved,
        approved_packet_hash=approved_packet_hash,
        transport=transport,
        token_guard=token_guard,
        repo=repo,
    )
    try:
        artifact = reply_json(result.text)
        # Prose only, and before its length is checked: a patch that holds a control is refused, never rewritten.
        if config.control_character_paths and isinstance(artifact, dict) and isinstance(artifact.get("summary"), str):
            artifact["summary"] = render_controls(artifact["summary"])
        jsonschema.validate(artifact, SCHEMA)
    except (ValueError, jsonschema.ValidationError) as exc:
        raise AssistantError("proposal_schema_invalid") from exc
    if token_guard is not None:
        for name in ("summary", "patch"):
            screen_text(artifact[name], token_guard.snapshot)
    if artifact["head"] != packet["head"]:
        raise AssistantError("proposal_head_mismatch")
    unseen = Waiting()  # A hidden character in the summary is refused after the patch has been checked.
    check_output_document({"summary": artifact["summary"]}, packet["files"],
                          extra_patterns=config.extra_sensitive_patterns, waiting=unseen,
                          placeholders=config.placeholder_credential_paths)
    paths = patch_paths(artifact["patch"], config, source_files=packet["files"], waiting=unseen)
    if not set(paths) <= {file["path"] for file in packet["files"]}:
        raise AssistantError("proposal_outside_review_scope")
    unseen.release()
    proposal = {
        "artifact": artifact,
        "approval_hash": digest(canonical(artifact)),
        "reservation": reservation,
        "applied": False,
    }
    with Ledger(ledger_path) as ledger:
        proposal["audit_receipt"] = ledger.append(
            {
                "event": "proposal_completed",
                "head": artifact["head"],
                "packet_hash": packet["packet_hash"],
                "proposal_hash": proposal["approval_hash"],
            }
        )
    return proposal
