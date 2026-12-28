"""Small provider adapters; no fallback, redirects, proxy inheritance or automatic retries."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import json
import math
import os
import re
import time
from urllib.parse import quote

import httpx

from .config import DEFAULT_ENDPOINTS, Config
from .errors import AssistantError, network_not_approved
from .liveness import SILENT, keepalive_options, lost_connection, trace
from .security import canonical, digest


# Status classes live in one table; 5 denotes the entire server-error class.
HTTP_ERROR_CODES = {
    401: "provider_http_unauthorized",
    403: "provider_http_forbidden",
    404: "provider_http_not_found",
    408: "provider_timeout",
    429: "provider_http_rate_limited",
    5: "provider_http_server_error",
    0: "provider_http_error",
}


@dataclass(frozen=True)
class Usage:
    """The token counts a reply reports. `output_tokens` is every output token billed, thinking included;
    `thinking_tokens` is the part of it the provider reports as thinking, where it reports one."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    thinking_tokens: int | None = None


@dataclass(frozen=True)
class ModelResult:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    thinking_tokens: int | None = None


def _not_json(_name: str):
    raise ValueError("NaN and Infinity are not JSON")


_ZERO = re.compile(r"-?0*(?:\.0*)?(?:[eE][+-]?[0-9]+)?")  # every digit before the exponent is a zero


def _number(text: str) -> int | float:
    """A number written with a point or an exponent.

    One whose digits say it is an integer is that integer, exactly: 2.0 and 2e0 are 2. That is
    asked of the digits as written, never of the binary value they round to, so
    2.0000000000000001 is not 2. A number which only rounding would make an integer is refused,
    and so is one too small to hold: what it says cannot be kept. Zero is zero whatever exponent
    it is written with.
    """
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("a number too large to hold")
    if _ZERO.fullmatch(text):
        return 0
    try:
        exact = Decimal(text)
        whole = exact == exact.to_integral_value()
    except ArithmeticError as exc:
        # An exponent past what the exact reading takes. The value is not zero and its float is
        # finite, so it is a number too small to hold.
        raise ValueError("a number too small to hold") from exc
    if whole:
        return int(exact)  # At most 309 digits: the value is finite and is not zero.
    if value.is_integer():
        raise ValueError("a number that only rounding would make an integer")
    return value


def _members(pairs: list) -> dict:
    members = dict(pairs)
    if len(members) != len(pairs):
        raise ValueError("a key is given twice")
    return members


def reply_json(text: str | bytes):
    """What a provider or a model sent, read as JSON and nothing wider.

    Python's reader also takes NaN and Infinity, turns a number too large to hold into
    infinity, and gives up on deep nesting with an error of its own kind. The canonical form
    that every screen and record uses can carry none of those values. They are refused here
    as text that is not JSON, so each route answers with the refusal it has for that.

    Two things JSON leaves open are settled here as well. A key given twice in one object
    says two things, and choosing between them is not ours to do: it is refused. A number
    such as 2.0 is the integer it equals, which is how the schemas for a reply read it, so
    a line number written that way is a line number. A number that is not an integer as
    written never becomes one: see `_number`.
    """
    try:
        return json.loads(text, parse_constant=_not_json, parse_float=_number, object_pairs_hook=_members)
    except RecursionError as exc:
        raise ValueError("nested too deeply") from exc
    except ArithmeticError as exc:  # No number may leave this reader as an error of its own kind.
        raise ValueError("a number that cannot be read") from exc


def _usage(value) -> int | None:
    return value if type(value) is int and 0 < value <= 2_000_000 else None


def _thinking(value, output: int | None) -> int | None:
    """A reported thinking count, kept only when it fits inside the output count that pays for it."""
    return value if type(value) is int and output is not None and 0 <= value <= output else None


def _details(usage: dict, name: str):
    details = usage.get(name)
    return details.get("reasoning_tokens") if isinstance(details, dict) else None


def read_usage(provider: str, data) -> Usage | None:
    """What a reply reports it used, read before anything about its answer is judged.

    None when the reply or its usage block is not an object: such a reply reports nothing usable.
    A count that is missing or out of range is None, never a guess.
    """
    if not isinstance(data, dict):
        return None
    usage = data if provider == "ollama" else data.get("usageMetadata" if provider == "google" else "usage")
    if usage is None:
        usage = {}
    if not isinstance(usage, dict):
        return None
    if provider == "google":
        # Include thought tokens when supplied; missing usage remains unreconciled.
        thoughts_raw = usage.get("thoughtsTokenCount", 0)
        thoughts = 0 if thoughts_raw == 0 and type(thoughts_raw) is int else _usage(thoughts_raw)
        candidates = usage.get("candidatesTokenCount")
        if "candidatesTokenCount" in usage and not (type(candidates) is int and candidates == 0):
            output = _usage(candidates)
        else:
            # A reply cut off while thinking reports its thoughts and no candidate count: it wrote none.
            # With no thought count either, nothing is known.
            output = 0 if thoughts else None
        total = output + thoughts if output is not None and thoughts is not None else None
        return Usage(_usage(usage.get("promptTokenCount")), total,
                     _thinking(thoughts, total) if "thoughtsTokenCount" in usage else None)
    if provider == "ollama":
        return Usage(_usage(usage.get("prompt_eval_count")), _usage(usage.get("eval_count")))
    if provider in {"openai", "anthropic"}:
        output = _usage(usage.get("output_tokens"))
        # The Responses API counts reasoning inside output_tokens; the Messages API reports no separate count.
        thinking = _details(usage, "output_tokens_details") if provider == "openai" else None
        return Usage(_usage(usage.get("input_tokens")), output, _thinking(thinking, output))
    output = _usage(usage.get("completion_tokens"))
    return Usage(_usage(usage.get("prompt_tokens")), output,
                 _thinking(_details(usage, "completion_tokens_details"), output))


def request_payload(config: Config, system: str, packet: dict, schema: dict) -> dict:
    """The exact request body for one provider. It never reads a credential."""
    from .knowledge_review import require_token_in_block

    payload = _payload(config, system, packet, schema)
    require_token_in_block(payload, packet)
    return payload


def _payload(config: Config, system: str, packet: dict, schema: dict) -> dict:
    from .knowledge_review import model_packet

    content = json.dumps(model_packet(packet), sort_keys=True, allow_nan=False)
    model = config.model
    if config.provider == "openai":
        return {
            "model": model,
            "instructions": system,
            "input": content,
            "max_output_tokens": config.max_output_tokens,
            "store": False,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "developer_review",
                    "strict": True,
                    "schema": schema,
                }
            },
        }
    if config.provider == "anthropic":
        return {
            "model": model,
            "system": system + "\nOutput JSON matching: " + json.dumps(schema),
            "messages": [{"role": "user", "content": content}],
            "max_tokens": config.max_output_tokens,
        }
    if config.provider == "google":
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": content}]}],
            "generationConfig": {
                "maxOutputTokens": config.max_output_tokens,
                "responseMimeType": "application/json",
            },
        }
        if config.thinking_level:
            # Thinking counts inside maxOutputTokens: a lower level leaves more of it for the answer.
            payload["generationConfig"]["thinkingConfig"] = {"thinkingLevel": config.thinking_level}
        payload["systemInstruction"]["parts"][0]["text"] += "\nJSON schema: " + json.dumps(schema)
        return payload
    if config.provider in {"compatible", "ollama"}:
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
            "stream": False,
        }
        if config.provider == "ollama":
            payload.update({"format": schema, "options": {"num_predict": config.max_output_tokens}})
        else:
            payload.update(
                {"max_tokens": config.max_output_tokens, "response_format": {"type": "json_object"}}
            )
            payload["messages"][0]["content"] += "\nJSON schema: " + json.dumps(schema)
        return payload
    raise AssistantError("provider_not_remote")


def request_shape(config: Config, system: str, packet: dict, schema: dict) -> tuple[str, dict, dict]:
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(config.key_name) if config.key_name else ""
    if key is None:
        raise AssistantError("provider_key_missing")
    if config.key_name and not key:
        raise AssistantError("provider_key_empty")
    if "\r" in key or "\n" in key:
        raise AssistantError("invalid_provider_key")
    url = config.resolved_endpoint
    payload = request_payload(config, system, packet, schema)
    if config.provider == "openai":
        headers["Authorization"] = "Bearer " + key
    elif config.provider == "anthropic":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    elif config.provider == "google":
        headers["x-goog-api-key"] = key
        url += "/models/" + quote(config.model, safe="") + ":generateContent"
    elif key:  # compatible and ollama; request_payload refused every other provider
        headers["Authorization"] = "Bearer " + key
    if key and config.provider in {"openai", "compatible"} and config.auth_header != "Authorization":
        headers.pop("Authorization", None)
        headers[config.auth_header] = key
    return url, headers, payload


def request_identity(url: str, headers: dict, payload: dict) -> tuple[str, bytes]:
    """Bind the exact wire body and destination without persisting credential values.

    Authentication header names are bound; their values are deliberately excluded.
    The named process environment remains the credential authority. Protocol header
    values are included only through this fixed, nonsecret allowlist.
    """
    body = canonical(payload)
    identity = {
        "method": "POST", "url": url,
        "header_names": sorted(name.lower() for name in headers),
        "protocol_headers": {name.lower(): value for name, value in headers.items()
                             if name.lower() in {"content-type", "anthropic-version"}},
        "body_sha256": digest(body),
    }
    return digest(canonical(identity)), body


def _answer(provider: str, data) -> str:
    """The text of a finished reply. A reply cut off, or without the expected fields, is refused here."""
    if not isinstance(data, dict):
        raise AssistantError("invalid_provider_response")
    try:
        if provider == "openai":
            if data.get("status") != "completed":
                raise AssistantError("provider_incomplete")
            return "".join(
                part["text"]
                for item in data["output"]
                if item.get("type") == "message"
                for part in item.get("content", [])
                if part.get("type") == "output_text"
            )
        if provider == "anthropic":
            if data.get("stop_reason") != "end_turn":
                raise AssistantError("provider_incomplete")
            return "".join(item["text"] for item in data["content"] if item.get("type") == "text")
        if provider == "google":
            candidate = data["candidates"][0]
            if candidate.get("finishReason") != "STOP":
                raise AssistantError("provider_incomplete")
            return "".join(p["text"] for p in candidate["content"]["parts"] if not p.get("thought"))
        if provider == "ollama":
            if data.get("done") is not True:
                raise AssistantError("provider_incomplete")
            return data["message"]["content"]
        choice = data["choices"][0]
        if choice.get("finish_reason") != "stop":
            raise AssistantError("provider_incomplete")
        return choice["message"]["content"]
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise AssistantError("invalid_provider_response") from exc


def parse_response(provider: str, data: dict) -> ModelResult:
    text = _answer(provider, data)
    usage = read_usage(provider, data)
    if usage is None:
        raise AssistantError("invalid_provider_response")
    return ModelResult(text, usage.input_tokens, usage.output_tokens, usage.thinking_tokens)


class UnbilledRefusal(AssistantError):
    """A documented zero-charge response, regardless of its error category."""


_OPENAI_QUOTA = frozenset({
    "credit_balance_exhausted", "organization_spend_limit_exceeded", "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded", "organization_usage_limit_exceeded", "insufficient_quota",
})


def _http_error(response: httpx.Response, config: Config, headers: dict, deadline: float) -> AssistantError:
    """Retain the status even when the bounded error envelope cannot be read."""
    provider = config.provider
    status = response.status_code
    key = status if status in HTTP_ERROR_CODES else 5 if 500 <= status <= 599 else 0
    details = {"http_status": status}
    try:
        body = bytearray()
        for block in response.iter_bytes():
            if len(body) + len(block) > 65536 or time.monotonic() > deadline:
                break
            body.extend(block)
        else:
            data = reply_json(bytes(body))
            error = data.get("error") if isinstance(data, dict) else None
            if isinstance(error, dict):
                field = {"google": "status", "anthropic": "type"}.get(provider, "code")
                status_name = error.get(field)
                if provider == "google" and status_name is None:
                    status_name = error.get("code")
                credentials = [value.removeprefix("Bearer ") for name, value in headers.items()
                               if name.lower() not in {"content-type", "anthropic-version"}]
                if (provider in {"google", "openai", "anthropic"}
                        and config.resolved_endpoint == DEFAULT_ENDPOINTS[provider]
                        and isinstance(status_name, str) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,63}", status_name)
                        and not any(value and (value in status_name or status_name in value) for value in credentials)):
                    details["provider_status"] = status_name
                    if set(data) == {"error"}:
                        if (provider == "google" and status in {400, 401, 402, 403, 404, 429}
                                and error.get("code", status) in (status, status_name)):
                            if status == 402:
                                return UnbilledRefusal("provider_quota_refused", details)
                            return UnbilledRefusal(HTTP_ERROR_CODES[key], details)
                        if provider == "openai" and status == 429 and status_name in _OPENAI_QUOTA:
                            return AssistantError("provider_quota_refused", details)
    except (ValueError, httpx.HTTPError):
        pass
    return AssistantError(HTTP_ERROR_CODES[key], details)


def invoke(
    config: Config,
    system: str,
    packet: dict,
    schema: dict,
    *,
    network_approved: bool,
    transport: httpx.BaseTransport | None = None,
    approved_request_hash: str | None = None,
    progress=None,
    on_usage=None,
) -> ModelResult:
    """Send one approved request and read its reply.

    The progress monitor reports phases and received blocks without imposing an idle limit.
    The HTTP client applies timeout_seconds to network operations. We also check elapsed
    time as blocks arrive. With stall_seconds enabled, TCP probes on the default transport
    can detect a lost connection sooner. A silent model can still have a live connection.
    on_usage receives reported usage before answer validation so a refusal can still settle.
    """
    progress = SILENT if progress is None else progress
    config.validate()
    if not config.allow_network or not network_approved:
        raise network_not_approved(config.allow_network, network_approved)
    url, headers, payload = request_shape(config, system, packet, schema)
    request_hash, body = request_identity(url, headers, payload)
    if approved_request_hash is not None and approved_request_hash != request_hash:
        raise AssistantError("request_approval_mismatch")
    started = time.monotonic()
    if transport is None and config.stall_seconds:
        # The transport the client would build for itself, except that the system probes an idle connection, so
        # a dead one fails instead of waiting out timeout_seconds. A live server answers probes while it thinks.
        transport = httpx.HTTPTransport(trust_env=False, socket_options=keepalive_options(config.stall_seconds))
    try:
        progress.phase("sending")
        with httpx.Client(
            timeout=config.timeout_seconds, trust_env=False, follow_redirects=False, transport=transport
        ) as client:
            with client.stream("POST", url, headers=headers, content=body,
                               extensions={"trace": trace(progress)}) as response:
                if response.status_code != 200:
                    raise _http_error(response, config, headers, started + config.timeout_seconds)
                progress.phase("receiving")
                chunks, length = [], 0
                for block in response.iter_bytes():
                    if time.monotonic() - started > config.timeout_seconds:
                        raise AssistantError("provider_deadline_exceeded", {"timeout_seconds": config.timeout_seconds})
                    length += len(block)
                    if length > 2_000_000:
                        raise AssistantError("provider_response_limit")
                    chunks.append(block)
                    progress.received(len(block))
        progress.phase("validating")
        try:
            data = reply_json(b"".join(chunks))
        except ValueError:
            raise AssistantError("provider_invalid_json", {"http_status": 200}) from None
    except httpx.TimeoutException as exc:
        # The system timing out an established connection (keep-alive probes unanswered) arrives here too: since
        # Python 3.10 an OSError with ETIMEDOUT is a TimeoutError, and httpcore maps that to ReadTimeout or
        # WriteTimeout. httpx's own timeout carries no errno, so only the system's is a lost connection.
        if isinstance(exc, (httpx.ReadTimeout, httpx.WriteTimeout)) and lost_connection(exc):
            if config.stall_seconds:
                raise AssistantError("provider_stalled", {"stall_seconds": config.stall_seconds}) from exc
            raise AssistantError("provider_connection_failed") from exc
        raise AssistantError("provider_timeout", {"timeout_seconds": config.timeout_seconds}) from exc
    except (httpx.NetworkError, httpx.ProtocolError, httpx.ProxyError) as exc:
        raise AssistantError("provider_connection_failed") from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise AssistantError("provider_transport_failed") from exc
    # The reply has been read. What follows keeps its own errors: a failure while settling is not the transport's.
    usage = read_usage(config.provider, data)
    limit = config.max_output_tokens
    exceeded = usage is not None and usage.output_tokens is not None and usage.output_tokens > limit
    if (usage is not None and not exceeded
            and (usage.input_tokens is not None or usage.output_tokens is not None)):
        progress.usage(usage.input_tokens, usage.output_tokens)
        if on_usage is not None:
            on_usage(usage)
    result = parse_response(config.provider, data)
    if exceeded:
        raise AssistantError("provider_usage_exceeds_limit")
    if not isinstance(result.text, str) or not result.text.strip():
        raise AssistantError("provider_empty_output")
    return result
