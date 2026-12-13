"""Usage a provider reports is settled when the reply that carries it is refused.

A reply that is cut off, has no usable text, or does not have the expected shape is still refused with the same
code as before. What changes is the ledger: when the same reply reports its token usage, that usage settles the
call's reservation at once, before the answer is judged, so the spend is not held as unknown. A reply without a
usable usage report keeps its reservation open, as before. Synthetic repositories and fake transports only.
"""

from dataclasses import replace
from decimal import Decimal
import json

import httpx
import pytest

from finassist.config import Config
from finassist.errors import AssistantError
from finassist.ledger import Ledger
from finassist.providers import parse_response
from finassist.review import review_packet
from finassist.scope import build_packet
from finassist.statistics import statistics
from test_history_evaluation import execute, model_suite
from test_model_gate import gate_case, run  # noqa: F401 - fixture registration
from test_model_policy import model_policy, policy_case  # noqa: F401 - fixture registration
from test_providers_review import envelope, model_config, response

USAGE = {"input_tokens": 100, "output_tokens": 100}
COST = Decimal("0.0003")  # 100 input tokens at 1 and 100 output tokens at 2 per million


def openai(status="incomplete", output=(), usage=USAGE):
    body = {"status": status, "output": list(output)}
    if usage is not None:
        body["usage"] = usage
    return body


# Each point between reading the reply and judging its answer that used to leave a reported usage unsettled.
REFUSED_WITH_USAGE = {
    "openai-incomplete": ("openai", openai(), "provider_incomplete"),
    "anthropic-max-tokens": ("anthropic", {"stop_reason": "max_tokens", "content": [], "usage": USAGE},
                             "provider_incomplete"),
    "google-max-tokens": ("google", {"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": []}}],
                                     "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 40,
                                                       "thoughtsTokenCount": 60}}, "provider_incomplete"),
    "compatible-length": ("compatible", {"choices": [{"finish_reason": "length", "message": {"content": ""}}],
                                         "usage": {"prompt_tokens": 100, "completion_tokens": 100}},
                          "provider_incomplete"),
    "ollama-not-done": ("ollama", {"done": False, "message": {"content": ""}, "prompt_eval_count": 100,
                                   "eval_count": 100}, "provider_incomplete"),
    "openai-shapeless-output": ("openai", openai("completed", [None]), "invalid_provider_response"),
    "google-no-candidates": ("google", {"usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 100}},
                             "invalid_provider_response"),
    "openai-empty": ("openai", envelope(""), "provider_empty_output"),
    "openai-blank": ("openai", envelope(" \n\t "), "provider_empty_output"),
    "compatible-null-content": ("compatible", {"choices": [{"finish_reason": "stop", "message": {"content": None}}],
                                               "usage": {"prompt_tokens": 100, "completion_tokens": 100}},
                                "provider_empty_output"),
}

# Replies with no usable usage report: the reservation stays open and nothing is guessed.
REFUSED_WITHOUT_USAGE = {
    "no-usage-block": ("openai", openai(usage=None), "provider_incomplete"),
    "empty-usage-block": ("openai", {**envelope(""), "usage": {}}, "provider_empty_output"),
    "one-count-missing": ("google", {"candidates": [{"finishReason": "MAX_TOKENS"}],
                                     "usageMetadata": {"promptTokenCount": 100}}, "provider_incomplete"),
    "usage-not-an-object": ("openai", {**envelope("{}"), "usage": [100, 100]}, "invalid_provider_response"),
    "body-not-an-object": ("openai", [USAGE], "invalid_provider_response"),
    "output-over-the-limit": ("openai", openai(usage={"input_tokens": 100, "output_tokens": 4097}),
                              "provider_incomplete"),
    "input-over-the-estimate": ("openai", openai(usage={"input_tokens": 1_999_999, "output_tokens": 100}),
                                "provider_incomplete"),
}


def review_config(provider):
    config = replace(model_config(), provider=provider)
    if provider == "compatible":
        config = replace(config, endpoint="https://models.example/v1/chat/completions",
                         allowed_hosts=("models.example",))
    return config


def review(repository, tmp_path, monkeypatch, provider, body):
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.setenv(name, "fictional")
    repo, base, head = repository
    packet = build_packet(repo, base, head, Config())
    state = tmp_path / "audit.db"
    with pytest.raises(AssistantError) as raised:
        review_packet(packet, review_config(provider), state, network_approved=True,
                      approved_packet_hash=packet["packet_hash"],
                      transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    with Ledger(state) as ledger:
        ledger.verify()
        return raised.value.code, ledger.open_reservations(), [row["payload"] for row in ledger.events()]


def settled(events):
    return [Decimal(event["actual"]) for event in events if event["event"] == "settled"]


@pytest.mark.parametrize("provider,body,code", REFUSED_WITH_USAGE.values(), ids=REFUSED_WITH_USAGE)
def test_a_refused_reply_on_the_review_route_settles_the_usage_it_reports(
        repository, tmp_path, monkeypatch, provider, body, code):
    refused, held, events = review(repository, tmp_path, monkeypatch, provider, body)
    assert refused == code and held == [] and settled(events) == [COST]
    usage = [event for event in events if event["event"] == "model_usage"]
    assert [(row["input_tokens"], row["output_tokens"]) for row in usage] == [(100, 100)]
    finished, = (event for event in events if event["event"] == "model_call_finished")
    assert finished["billing"] == "settled" and finished["code"] == code
    # The usage is recorded and settled before the answer is judged, never after it.
    order = [event["event"] for event in events]
    assert order.index("model_usage") < order.index("settled") < order.index("model_call_finished")


@pytest.mark.parametrize("text,code", [("not json", "review_json_invalid"), ("{}", "review_schema_invalid")])
def test_a_reply_refused_by_the_review_checks_was_already_settled(repository, tmp_path, monkeypatch, text, code):
    refused, held, events = review(repository, tmp_path, monkeypatch, "openai", envelope(text))
    assert refused == code and held == [] and settled(events) == [COST]


@pytest.mark.parametrize("provider,body,code", REFUSED_WITHOUT_USAGE.values(), ids=REFUSED_WITHOUT_USAGE)
def test_a_refused_reply_without_usable_usage_keeps_its_reservation(
        repository, tmp_path, monkeypatch, provider, body, code):
    refused, held, events = review(repository, tmp_path, monkeypatch, provider, body)
    assert refused == code and len(held) == 1 and settled(events) == []
    finished, = (event for event in events if event["event"] == "model_call_finished")
    assert finished["billing"] == "unknown"


def test_usage_above_the_estimate_is_still_refused_after_a_good_answer(repository, tmp_path, monkeypatch):
    value = envelope(json.dumps(response(build_packet(*repository, Config()))))
    value["usage"] = {"input_tokens": 1_999_999, "output_tokens": 100}
    refused, held, events = review(repository, tmp_path, monkeypatch, "openai", value)
    assert refused == "provider_usage_exceeds_limit" and len(held) == 1 and settled(events) == []
    assert [event["event"] for event in events].count("provider_usage_out_of_bounds") == 1


# The gate route: the same refusals, the same codes, and no open reservation added to the reasons.
GATE_REFUSALS = {
    "incomplete": (lambda _packet: openai(), "provider_incomplete"),
    "empty": (lambda _packet: envelope(""), "provider_empty_output"),
    "shapeless-output": (lambda _packet: openai("completed", [{"type": "message", "content": None}]),
                         "invalid_provider_response"),
}


@pytest.mark.parametrize("handler,code", GATE_REFUSALS.values(), ids=GATE_REFUSALS)
def test_a_refused_reply_on_the_gate_route_settles_and_reports_its_usage(gate_case, handler, code):  # noqa: F811
    report, calls = run(gate_case, handler)
    assert len(calls) == 1 and report["verdict"] == "BLOCKED" and report["reasons"] == [code]
    assert report["outcome_class"] == "incomplete" and "outcome_phase" not in report
    assert report["usage"] == USAGE
    assert report["spend"]["reserved_usd"] == "0" and Decimal(report["spend"]["actual_usd"]) == COST
    with Ledger(gate_case["state"] / "audit.sqlite", read_only=True) as ledger:
        assert ledger.open_reservations() == []
    # Nothing is held, so the next policy-approved call is not refused for unreconciled spend.
    report, calls = run(gate_case)
    assert len(calls) == 1 and report["verdict"] == "PASS"


def test_a_gate_reply_without_usage_still_holds_its_spend(gate_case):  # noqa: F811
    report, calls = run(gate_case, lambda _packet: openai(usage=None))
    assert len(calls) == 1 and report["reasons"] == ["provider_incomplete", "unreconciled_model_usage"]
    assert report["usage"] == {"input_tokens": None, "output_tokens": None}
    assert report["spend"]["actual_usd"] is None and Decimal(report["spend"]["reserved_usd"]) > 0
    report, calls = run(gate_case)
    assert not calls and report["reasons"] == ["unreconciled_model_usage"]


def test_a_gate_reply_refused_by_the_review_schema_was_already_settled(gate_case):  # noqa: F811
    report, _ = run(gate_case, lambda _packet: envelope("{}"))
    assert report["reasons"] == ["review_schema_invalid"] and report["outcome_phase"] == "reply"
    assert report["usage"] == USAGE and Decimal(report["spend"]["actual_usd"]) == COST


def test_a_history_trial_with_a_refused_reply_records_its_usage(gate_case):  # noqa: F811
    result, calls = execute(gate_case, model_suite(gate_case), lambda _packet: openai(), trials=2)
    first, second = result["cases"][0]["runs"]
    assert len(calls) == 1 and first["status"] == "blocked" and first["reason"] == ["provider_incomplete"]
    assert Decimal(first["actual_usd"]) == COST and second["status"] == "not-run"
    with Ledger(gate_case["state"] / "audit.sqlite", read_only=True) as ledger:
        assert ledger.open_reservations() == []


# Thinking tokens: recorded on their own where the provider reports them; the cost is unchanged.
def google_body(usage, reason="STOP"):
    return {"candidates": [{"finishReason": reason, "content": {"parts": [{"text": "{}"}]}}], "usageMetadata": usage}


@pytest.mark.parametrize("provider,body,expected", [
    ("google", google_body({"promptTokenCount": 100, "candidatesTokenCount": 40, "thoughtsTokenCount": 60}),
     (100, 100, 60)),
    ("google", google_body({"promptTokenCount": 100, "candidatesTokenCount": 40}), (100, 40, None)),
    ("google", google_body({"promptTokenCount": 100, "candidatesTokenCount": 40, "thoughtsTokenCount": 0}),
     (100, 40, 0)),
    ("openai", {**envelope("{}"), "usage": {**USAGE, "output_tokens_details": {"reasoning_tokens": 70}}},
     (100, 100, 70)),
    ("openai", {**envelope("{}"), "usage": {**USAGE, "output_tokens_details": {"reasoning_tokens": 101}}},
     (100, 100, None)),
    ("openai", {**envelope("{}"), "usage": {**USAGE, "output_tokens_details": [70]}}, (100, 100, None)),
    ("compatible", {"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 100,
                              "completion_tokens_details": {"reasoning_tokens": 30}}}, (100, 100, 30)),
    ("anthropic", {"stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}], "usage": USAGE},
     (100, 100, None)),
    ("ollama", {"done": True, "message": {"content": "{}"}, "prompt_eval_count": 100, "eval_count": 100},
     (100, 100, None)),
], ids=["google", "google-none", "google-zero", "openai", "openai-above-output", "openai-shapeless", "compatible",
        "anthropic", "ollama"])
def test_thinking_tokens_are_counted_apart_and_stay_inside_the_output(provider, body, expected):
    result = parse_response(provider, body)
    assert (result.input_tokens, result.output_tokens, result.thinking_tokens) == expected


def test_thinking_tokens_are_recorded_and_the_cost_still_covers_them(repository, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fictional")
    repo, base, head = repository
    packet = build_packet(repo, base, head, Config())
    body = google_body({"promptTokenCount": 100, "candidatesTokenCount": 40, "thoughtsTokenCount": 60})
    body["candidates"][0]["content"]["parts"] = [{"text": "thinking", "thought": True},
                                                 {"text": json.dumps(response(packet))}]
    state = tmp_path / "audit.db"
    report = review_packet(packet, review_config("google"), state, network_approved=True,
                           approved_packet_hash=packet["packet_hash"],
                           transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    assert report["status"] == "findings"
    with Ledger(state) as ledger:
        events = [row["payload"] for row in ledger.events()]
    usage, = (event for event in events if event["event"] == "model_usage")
    assert (usage["input_tokens"], usage["output_tokens"], usage["thinking_tokens"]) == (100, 100, 60)
    assert settled(events) == [COST]  # the 60 thinking tokens are paid at the output price, as before


def test_a_usage_record_without_thinking_tokens_has_the_earlier_shape(repository, tmp_path, monkeypatch):
    refused, _, events = review(repository, tmp_path, monkeypatch, "openai", openai())
    usage, = (event for event in events if event["event"] == "model_usage")
    assert refused == "provider_incomplete" and "thinking_tokens" not in usage


def test_a_ledger_from_before_thinking_tokens_still_reads(tmp_path):
    path = tmp_path / "audit.db"
    with Ledger(path) as ledger:
        earlier = ledger.reserve(Decimal("0.01"), Decimal(5), Decimal(1))
        ledger.append({"event": "model_usage", "reservation": earlier, "input_tokens": 100, "output_tokens": 100})
        ledger.settle(earlier, COST)
        later = ledger.reserve(Decimal("0.01"), Decimal(5), Decimal(1))
        ledger.append({"event": "model_usage", "reservation": later, "input_tokens": 100, "output_tokens": 100,
                       "thinking_tokens": 60})
        ledger.settle(later, COST)
        assert ledger.verify() == 6
    day, = statistics(path, Config())["daily"]
    assert (day["input"], day["output"], day["unknown"], Decimal(day["usd"])) == (200, 200, 0, 2 * COST)
