"""A packet limit above the default comes with the time and output limits one request at it needs. Synthetic data only."""

from dataclasses import replace
import json

import pytest

from test_detect_proposal import LAYOUT, PROVIDER, _commit, _proposal, _repo
from finassist.config import DEFAULT_PACKET_BYTES, LONGEST_CALL_SECONDS, Config, call_limits, config_hash, short_call_limits
from finassist.health import config_warnings
from finassist.review import ENVELOPE_ALLOWANCE, reserved_usd
from test_google_thinking import google, payload


@pytest.mark.parametrize("packet_bytes,limits", [
    (1, {}),
    (DEFAULT_PACKET_BYTES, {}),
    (DEFAULT_PACKET_BYTES + 1, {"timeout_seconds": 300, "max_output_tokens": 32_768}),
    (2_400_000, {"timeout_seconds": 1200, "max_output_tokens": 32_768}),  # the size that timed out at 60 seconds
    (2_400_001, {"timeout_seconds": 1201, "max_output_tokens": 32_768}),
    (8_000_000, {"timeout_seconds": LONGEST_CALL_SECONDS, "max_output_tokens": 32_768}),
])
def test_the_limits_follow_the_packet_limit_between_a_floor_and_a_ceiling(packet_bytes, limits):
    assert call_limits(packet_bytes) == limits


def test_only_a_limit_below_what_is_needed_is_named_and_none_is_lowered():
    stated = {"timeout_seconds": 60, "max_output_tokens": 65_536}
    assert short_call_limits(stated, 2_400_000) == {"timeout_seconds": 1200}
    assert short_call_limits({"timeout_seconds": 3600, "max_output_tokens": 65_536}, 2_400_000) == {}
    assert short_call_limits(stated, DEFAULT_PACKET_BYTES) == {}


@pytest.mark.parametrize("level,seconds,expected", [
    ("high", 60, True), ("high", 299, True), ("high", 300, False), ("high", 301, False),
    ("medium", 60, False), ("low", 60, False), ("", 60, False),
])
def test_google_thinking_timeout_advice(level, seconds, expected):
    config = google(thinking_level=level, timeout_seconds=seconds)
    before = config_hash(config), payload(config)
    hints = [w["hint"] for w in config_warnings(config) if w["code"] == "thinking_level_needs_timeout"]
    assert len(hints) == int(expected)
    if expected:
        assert "timeout_seconds" in hints[0] and "300" in hints[0] and "thinking_level" in hints[0]
    assert (config_hash(config), payload(config)) == before


@pytest.mark.parametrize("provider", ["openai", "anthropic", "compatible", "ollama", "offline"])
def test_short_timeout_advice_is_google_specific(provider):
    # Even before validation rejects a Google-only option, do not recommend it to another provider.
    config = replace(google(thinking_level="high", timeout_seconds=60), provider=provider)
    assert all(w["code"] != "thinking_level_needs_timeout" for w in config_warnings(config))


def _large_change(tmp_path):
    """A repository whose latest change needs a packet well above the default limit."""
    line = "value = compute_total(opening, deposits)  # synthetic {n:07d}\n"
    body = lambda seed: "".join(line.format(n=seed * 100_000 + n) for n in range(60_000 // len(line)))  # noqa: E731
    repo = _repo(tmp_path, {**LAYOUT, **{f"engine/part_{n}.py": body(n) for n in range(4)}})
    _commit(repo, {f"engine/part_{n}.py": body(n + 10) for n in range(4)}, "Synthetic large change")
    return repo


def test_init_detect_raises_the_time_and_output_limits_with_the_packet_limit(tmp_path, capsys):
    repo = _large_change(tmp_path)
    proposal = _proposal(capsys, ["init", "--detect", "--repo", str(repo), *PROVIDER])
    config = proposal["config"]
    assert config["max_packet_bytes"] > DEFAULT_PACKET_BYTES
    limits = call_limits(config["max_packet_bytes"])
    assert {name: config[name] for name in limits} == limits
    assert {"code": "call_limits_raised_for_packet_limit", **limits} in proposal["warnings"]
    for name, value in limits.items():
        assert {"value": value, "rule": "one_packet_at_the_limit", "document": "config"} in proposal["evidence"][name]
    # The run budget reserves every output token the raised limit allows, so it is worked out after it.
    assert config.get("max_run_usd", Config().max_run_usd) >= float(reserved_usd(config["max_packet_bytes"] + ENVELOPE_ALLOWANCE,
                                                       limits["max_output_tokens"], 1, 2))
    # The gate policy draft follows the same rule for its own request limit.
    model = proposal["gate_policy_draft"]["model_review"]
    assert {name: model[name] for name in limits} == call_limits(model["max_request_bytes"])
    # Nothing in either is left for doctor to warn about.
    assert "call_limits_below_packet_limit" not in {w["code"] for w in config_warnings(
        replace(Config(), **{k: v for k, v in config.items() if k in Config.__dataclass_fields__}))}


def test_a_stated_limit_that_is_enough_is_kept(tmp_path, capsys):
    repo = _large_change(tmp_path)
    stated = tmp_path / "stated.json"
    stated.write_text(json.dumps({"timeout_seconds": 1800, "max_output_tokens": 65_536}), encoding="utf-8")
    proposal = _proposal(capsys, ["--config", str(stated), "init", "--detect", "--repo", str(repo), *PROVIDER])
    assert "call_limits_raised_for_packet_limit" not in {w["code"] for w in proposal["warnings"]}
    assert not {"timeout_seconds", "max_output_tokens"} & set(proposal["evidence"])


def test_doctor_names_each_limit_too_small_for_the_packet_limit():
    large = Config(provider="openai", model="operator-selected", max_packet_bytes=2_400_000)
    warning = {w["code"]: w for w in config_warnings(large)}["call_limits_below_packet_limit"]
    assert warning["needed"] == {"timeout_seconds": 1200, "max_output_tokens": 32_768}
    assert "call_limits_below_packet_limit" not in {
        w["code"] for w in config_warnings(replace(large, timeout_seconds=1200, max_output_tokens=32_768))}
    # An offline configuration makes no call, and a packet within the default needs nothing more.
    for config in (replace(large, provider="offline", model=""), replace(large, max_packet_bytes=DEFAULT_PACKET_BYTES)):
        assert "call_limits_below_packet_limit" not in {w["code"] for w in config_warnings(config)}
