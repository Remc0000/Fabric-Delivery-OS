"""Pinned Agent Framework inference adapter; no tools, server agents or auth grants."""

from __future__ import annotations

import base64
import binascii
from importlib import metadata
import json
import time
from typing import TYPE_CHECKING

from .agent_runtime import AgentRuntimeConfig, RuntimeDenied

if TYPE_CHECKING:
    from httpx2 import AsyncClient, Request


SDK_VERSIONS = {
    "agent-framework-core": "1.26.0",
    "agent-framework-openai": "1.18.2",
    "azure-identity": "1.25.3",
    "openai": "3.57.0",
    "httpx2": "2.16.2",
}
_SCOPE = "https://cognitiveservices.azure.com/.default"


def _check_versions() -> None:
    for name, expected in SDK_VERSIONS.items():
        try:
            actual = metadata.version(name)
        except metadata.PackageNotFoundError:
            raise RuntimeDenied("runtime_sdk_unavailable") from None
        if actual != expected:
            raise RuntimeDenied("runtime_sdk_version_mismatch")


def _check_identity(token: str, config: AgentRuntimeConfig) -> None:
    """Check returned MI context, not a JWT signature or human authorization."""
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        claims: dict[str, object] = {}
        for key, value in pairs:
            if key in claims:
                raise ValueError("duplicate claim")
            claims[key] = value
        return claims

    try:
        if not isinstance(token, str):
            raise ValueError("invalid token")
        parts = token.split(".")
        if len(parts) != 3 or not all(parts) or len(token) > 65_536:
            raise ValueError("invalid token")
        payload = parts[1].encode("ascii")
        raw = base64.b64decode(
            payload + b"=" * (-len(payload) % 4), altchars=b"-_", validate=True,
        )
        claims = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, UnicodeError, binascii.Error):
        raise RuntimeDenied("runtime_identity_mismatch") from None
    if not isinstance(claims, dict):
        raise RuntimeDenied("runtime_identity_mismatch")
    client_ids = [claims[name] for name in ("appid", "azp") if name in claims]
    if (
        not client_ids or any(value != config.managed_identity_client_id for value in client_ids)
        or claims.get("oid") != config.managed_identity_object_id
        or claims.get("tid") != config.tenant_id
        or claims.get("aud") not in (
            "https://cognitiveservices.azure.com", "https://cognitiveservices.azure.com/",
        )
        or type(claims.get("exp")) is not int or claims["exp"] <= time.time()
        or type(claims.get("nbf")) is not int or claims["nbf"] > time.time()
    ):
        raise RuntimeDenied("runtime_identity_mismatch")


class _RequestGuard:
    def __init__(self, config: AgentRuntimeConfig, prompt: str) -> None:
        self.config = config
        self.prompt = prompt
        self.calls = 0

    async def __call__(self, request: Request) -> None:
        self.calls += 1
        if self.calls != 1:
            raise RuntimeDenied("runtime_bounds_mismatch")
        expected_path = f"/openai/deployments/{self.config.deployment}/chat/completions"
        if (
            str(request.url).split("/openai/", 1)[0] != self.config.endpoint
            or request.url.path != expected_path or request.method != "POST"
            or list(request.url.params.multi_items()) != [("api-version", self.config.api_version)]
            or "api-key" in request.headers
        ):
            raise RuntimeDenied("runtime_binding_changed")
        authorization = request.headers.get("authorization", "")
        if not authorization.startswith("Bearer "):
            raise RuntimeDenied("runtime_identity_mismatch")
        _check_identity(authorization[7:], self.config)
        try:
            body = json.loads(await request.aread())
        except (ValueError, UnicodeError):
            raise RuntimeDenied("runtime_response_invalid") from None
        if not isinstance(body, dict) or (
            body.get("model") != self.config.deployment
            or body.get("max_completion_tokens") != self.config.max_output_tokens
            or type(body.get("max_completion_tokens")) is not int
            or body.get("tool_choice") not in (None, "none")
            or body.get("tools") not in (None, [])
            or body.get("store") is not False or body.get("stream", False) is not False
            or any(name in body for name in (
                "functions", "function_call", "conversation_id", "web_search_options",
            ))
        ):
            raise RuntimeDenied("runtime_bounds_mismatch")
        messages = body.get("messages")
        if not isinstance(messages, list) or len(messages) != 2:
            raise RuntimeDenied("runtime_binding_changed")
        for message, role, text in zip(
            messages, ("system", "user"), (self.config.instructions, self.prompt),
        ):
            if not isinstance(message, dict) or message.get("role") != role:
                raise RuntimeDenied("runtime_binding_changed")
            content = message.get("content")
            if isinstance(content, list):
                if any(
                    not isinstance(item, dict) or set(item) != {"type", "text"}
                    or item["type"] != "text" or not isinstance(item["text"], str)
                    for item in content
                ):
                    raise RuntimeDenied("runtime_binding_changed")
                content = "".join(item["text"] for item in content)
            if content != text:
                raise RuntimeDenied("runtime_binding_changed")


def _http_client(guard: _RequestGuard) -> AsyncClient:
    import httpx2
    return httpx2.AsyncClient(
        follow_redirects=False, timeout=120, event_hooks={"request": [guard]},
    )


async def invoke_foundry(config: AgentRuntimeConfig, prompt: str) -> dict[str, object]:
    """Actual SDK invocation for a separately authorized trusted host, never a CLI gate."""
    _check_versions()
    from agent_framework import Agent, AgentFrameworkException
    from agent_framework.openai import OpenAIChatCompletionClient, OpenAIChatCompletionOptions
    from azure.core.exceptions import AzureError
    from azure.identity.aio import ManagedIdentityCredential
    from openai import AsyncAzureOpenAI, OpenAIError

    credential = ManagedIdentityCredential(client_id=config.managed_identity_client_id)
    guard = _RequestGuard(config, prompt)

    async def token_provider() -> str:
        try:
            token = await credential.get_token(_SCOPE)
        except AzureError:
            raise RuntimeDenied("runtime_identity_failed") from None
        _check_identity(token.token, config)
        return token.token

    try:
        async with _http_client(guard) as http:
            async with AsyncAzureOpenAI(
                azure_endpoint=config.endpoint, azure_deployment=config.deployment,
                api_version=config.api_version, azure_ad_token_provider=token_provider,
                max_retries=0, timeout=120, http_client=http,
                _strict_response_validation=True,
            ) as sdk:
                async with OpenAIChatCompletionClient(
                    model=config.deployment, async_client=sdk,
                    azure_endpoint=config.endpoint, api_version=config.api_version,
                    instruction_role="system",
                ) as client:
                    agent = Agent(client=client, instructions=config.instructions, tools=None)
                    response = await agent.run(
                        prompt, options=OpenAIChatCompletionOptions(
                            max_tokens=config.max_output_tokens, tool_choice="none", store=False,
                        ),
                    )
        if guard.calls != 1 or response.finish_reason != "stop":
            raise RuntimeDenied("runtime_response_invalid")
        usage = response.usage_details
        if not isinstance(usage, dict) or any(
            type(usage.get(name)) is not int for name in (
                "input_token_count", "output_token_count", "total_token_count",
            )
        ):
            raise RuntimeDenied("runtime_usage_unknown")
        return {
            "text": response.text, "input_tokens": usage["input_token_count"],
            "output_tokens": usage["output_token_count"],
            "total_tokens": usage["total_token_count"],
        }
    except (AgentFrameworkException, OpenAIError):
        raise RuntimeDenied("runtime_provider_failed") from None
    finally:
        await credential.close()
