"""thinking_level: the google provider's thinking level, opt-in, sent only when set (#186)."""

from dataclasses import replace

from jsonschema import Draft202012Validator
import pytest

from test_model_policy import model_policy
from finassist import providers, review
from finassist.config import Config, config_identity
from finassist.document_schemas import document_schema
from finassist.errors import AssistantError
from finassist.model_policy import policy_config_fields
from finassist.policy_fixtures import load_policy_config


def google(**changes) -> Config:
    return replace(Config(), provider="google", model="synthetic-model", **changes)


def payload(config: Config) -> dict:
    return providers.request_payload(config, "synthetic system", {"files": []}, review.review_schema())


@pytest.mark.parametrize("level", ["low", "medium", "high"])
def test_a_thinking_level_is_sent_with_the_output_limit(level):
    generation = payload(google(thinking_level=level).validate())["generationConfig"]
    assert generation["thinkingConfig"] == {"thinkingLevel": level}
    assert generation["maxOutputTokens"] == Config().max_output_tokens


def test_unset_the_request_and_the_identity_are_unchanged():
    config = google().validate()
    assert "thinkingConfig" not in payload(config)["generationConfig"]
    assert "thinking_level" not in config_identity(config)
    assert config_identity(google(thinking_level="low"))["thinking_level"] == "low"


@pytest.mark.parametrize("changes", [
    {"thinking_level": "extreme"}, {"thinking_level": "LOW"}, {"thinking_level": " low"},
])
def test_a_level_that_is_not_one_of_the_three_is_refused(changes):
    with pytest.raises(AssistantError) as caught:
        google(**changes).validate()
    assert caught.value.code == "invalid_thinking_level"


@pytest.mark.parametrize("provider", ["openai", "anthropic", "ollama", "compatible"])
def test_another_provider_refuses_a_thinking_level(provider):
    with pytest.raises(AssistantError) as caught:
        replace(Config(), provider=provider, model="synthetic-model", thinking_level="low").validate()
    assert caught.value.code == "invalid_thinking_level"


def gate_model(**changes) -> dict:
    document = model_policy()
    document["model_review"].update(
        provider="google", endpoint="https://generativelanguage.googleapis.com/v1beta",
        allowed_host="generativelanguage.googleapis.com", api_key_env="GEMINI_API_KEY", **changes)
    return document


def test_a_gate_policy_carries_the_level_to_the_request():
    schema = Draft202012Validator(document_schema("gate-policy"))
    document = gate_model(thinking_level="medium")
    schema.validate(document)
    config = load_policy_config(policy_config_fields(document["model_review"], None), None)
    assert config.thinking_level == "medium"
    assert payload(config)["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "medium"}
    unset = load_policy_config(policy_config_fields(gate_model()["model_review"], None), None)
    assert unset.thinking_level == "" and "thinkingConfig" not in payload(unset)["generationConfig"]


@pytest.mark.parametrize("level", ["", "extreme", 1])
def test_a_gate_policy_names_one_of_the_three_levels(level):
    errors = list(Draft202012Validator(document_schema("gate-policy")).iter_errors(gate_model(thinking_level=level)))
    assert errors


@pytest.mark.parametrize("provider", ["openai", "anthropic", "compatible", "ollama"])
def test_the_gate_policy_schema_refuses_a_level_with_another_provider(provider):
    document = gate_model(thinking_level="low")
    document["model_review"]["provider"] = provider
    assert list(Draft202012Validator(document_schema("gate-policy")).iter_errors(document))


@pytest.mark.parametrize("provider", ["openai", "anthropic", "compatible", "ollama", "offline", None])
def test_the_configuration_schema_refuses_a_level_with_another_provider(provider):
    document = {"thinking_level": "low", "model": "synthetic-model"}
    if provider is not None:
        document["provider"] = provider
    assert list(Draft202012Validator(document_schema("config")).iter_errors(document))


def test_the_configuration_schema_accepts_a_level_with_google_and_no_level_with_any_provider():
    schema = Draft202012Validator(document_schema("config"))
    assert not list(schema.iter_errors({"provider": "google", "model": "synthetic-model", "thinking_level": "high"}))
    assert not list(schema.iter_errors({"provider": "openai", "model": "synthetic-model", "thinking_level": ""}))
    assert not list(schema.iter_errors({"provider": "openai", "model": "synthetic-model"}))
