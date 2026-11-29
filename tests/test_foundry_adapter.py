import asyncio
import base64
import json
from importlib import metadata
import socket
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

try:
    for distribution in (
        "agent-framework-core", "agent-framework-openai", "azure-identity", "openai", "httpx2",
    ):
        metadata.version(distribution)
except metadata.PackageNotFoundError:
    raise unittest.SkipTest("the optional runtime extra is required for SDK wire tests") from None

from azure.core.credentials import AccessToken
from azure.core.exceptions import AzureError
import httpx2

from fabric_delivery_core.agent_runtime import AgentRuntimeConfig, RuntimeDenied
from fabric_delivery_core.foundry_adapter import (
    _check_identity, _RequestGuard, invoke_foundry,
)


def config():
    return AgentRuntimeConfig(
        "https://synthetic-runtime.openai.azure.com", "synthetic-model", "2024-10-21",
        str(uuid4()), str(uuid4()), str(uuid4()), "Analyze only. Execute nothing.",
        4096, 16, 4096,
    )


def token(configuration, **changes):
    claims = {
        "aud": "https://cognitiveservices.azure.com",
        "tid": configuration.tenant_id, "appid": configuration.managed_identity_client_id,
        "oid": configuration.managed_identity_object_id,
        "exp": int(time.time()) + 3600, "nbf": int(time.time()) - 10,
        **changes,
    }
    encoded = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"synthetic.{encoded}.synthetic"


class FakeIdentity:
    def __init__(self, value):
        self.value = value
        self.scopes = []
        self.closed = False
        self.error = None

    async def get_token(self, *scopes):
        self.scopes.append(scopes)
        if self.error:
            raise self.error
        return AccessToken(self.value, int(time.time()) + 3600)

    async def close(self):
        self.closed = True


class FoundryAdapterTests(unittest.TestCase):
    def setUp(self):
        self.configuration = config()
        self.identity = FakeIdentity(token(self.configuration))
        self.requests = []
        self.http = None
        self.reply = {
            "id": "chatcmpl-synthetic", "object": "chat.completion",
            "created": int(time.time()), "model": "synthetic-model",
            "choices": [{
                "index": 0, "message": {"role": "assistant", "content": "Synthetic answer"},
                "finish_reason": "stop", "logprobs": None,
            }],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
        }
        self.status = 200
        self.headers = {}

    def client(self, guard):
        async def respond(request):
            self.requests.append(request)
            return httpx2.Response(self.status, json=self.reply, headers=self.headers)

        self.http = httpx2.AsyncClient(
            transport=httpx2.MockTransport(respond), follow_redirects=False,
            event_hooks={"request": [guard]},
        )
        return self.http

    def invoke(self):
        with (
            patch("azure.identity.aio.ManagedIdentityCredential", return_value=self.identity) as factory,
            patch("fabric_delivery_core.foundry_adapter._http_client", side_effect=self.client),
            patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden")),
        ):
            try:
                return asyncio.run(invoke_foundry(self.configuration, "Synthetic incident"))
            finally:
                factory.assert_called_once_with(
                    client_id=self.configuration.managed_identity_client_id,
                )

    def test_real_sdk_sends_one_bound_nonstored_toolless_request_and_returns_usage(self):
        with patch.dict("os.environ", {
            "OPENAI_API_KEY": "synthetic-wrong-key",
            "AZURE_OPENAI_API_KEY": "synthetic-wrong-azure-key",
            "AZURE_OPENAI_AD_TOKEN": "synthetic-wrong-token",
            "AZURE_OPENAI_ENDPOINT": "https://wrong.example.invalid",
        }):
            packet = self.invoke()
        self.assertEqual(packet, {
            "text": "Synthetic answer", "input_tokens": 3, "output_tokens": 2,
            "total_tokens": 5,
        })
        self.assertEqual(len(self.requests), 1)
        request = self.requests[0]
        body = json.loads(request.content)
        self.assertEqual(body["max_completion_tokens"], 16)
        self.assertNotIn("tool_choice", body)
        self.assertIs(body["store"], False)
        self.assertNotIn("tools", body)
        self.assertNotIn("api-key", request.headers)
        self.assertTrue(request.headers["authorization"].startswith("Bearer "))
        self.assertEqual(self.identity.scopes, [
            ("https://cognitiveservices.azure.com/.default",),
        ])
        self.assertTrue(self.identity.closed)
        self.assertTrue(self.http.is_closed)

    def test_retryable_provider_error_is_not_retried_or_echoed(self):
        self.status = 429
        self.reply = {"error": {"message": "synthetic-private-marker", "type": "rate_limit"}}
        with self.assertRaises(RuntimeDenied) as caught:
            self.invoke()
        self.assertEqual(caught.exception.reason, "runtime_provider_failed")
        self.assertNotIn("synthetic-private-marker", str(caught.exception))
        self.assertEqual(len(self.requests), 1)
        self.assertTrue(self.identity.closed)
        self.assertTrue(self.http.is_closed)

    def test_redirect_does_not_forward_a_bearer(self):
        self.status = 307
        self.headers = {"location": "https://wrong.example.invalid"}
        with self.assertRaises(RuntimeDenied):
            self.invoke()
        self.assertEqual(len(self.requests), 1)

    def test_missing_provider_usage_never_becomes_zero(self):
        del self.reply["usage"]
        with self.assertRaises(RuntimeDenied) as caught:
            self.invoke()
        self.assertEqual(caught.exception.reason, "runtime_usage_unknown")

    def test_truncated_generation_is_not_success(self):
        self.reply["choices"][0]["finish_reason"] = "length"
        with self.assertRaises(RuntimeDenied) as caught:
            self.invoke()
        self.assertEqual(caught.exception.reason, "runtime_response_invalid")

    def test_wrong_identity_is_refused_before_http_even_with_environment_key(self):
        self.identity.value = token(self.configuration, oid=str(uuid4()))
        with patch.dict("os.environ", {"AZURE_OPENAI_API_KEY": "synthetic-wrong-key"}):
            with self.assertRaises(RuntimeDenied):
                self.invoke()
        self.assertEqual(self.requests, [])
        self.assertTrue(self.identity.closed)

    def test_identity_error_is_closed_and_never_falls_back(self):
        self.identity.error = AzureError("synthetic-private-marker")
        with self.assertRaises(RuntimeDenied) as caught:
            self.invoke()
        self.assertNotIn("synthetic-private-marker", str(caught.exception))
        self.assertEqual(self.requests, [])
        self.assertTrue(self.identity.closed)

    def test_wrong_sdk_version_refuses_before_credential_construction(self):
        with (
            patch("fabric_delivery_core.foundry_adapter.metadata.version", return_value="0.0"),
            patch("azure.identity.aio.ManagedIdentityCredential") as factory,
        ):
            with self.assertRaises(RuntimeDenied) as caught:
                asyncio.run(invoke_foundry(self.configuration, "Synthetic incident"))
        self.assertEqual(caught.exception.reason, "runtime_sdk_version_mismatch")
        factory.assert_not_called()

    def test_token_context_is_exact_and_current(self):
        for changes in (
            {"tid": str(uuid4())}, {"appid": str(uuid4())}, {"azp": str(uuid4())},
            {"oid": str(uuid4())}, {"aud": "https://wrong.example.invalid"},
            {"exp": 0}, {"nbf": int(time.time()) + 300}, {"exp": True},
        ):
            with self.subTest(changes=changes), self.assertRaises(RuntimeDenied):
                _check_identity(token(self.configuration, **changes), self.configuration)

    def test_guard_refuses_second_or_unbound_request_before_transport(self):
        async def check():
            guard = _RequestGuard(self.configuration, "Synthetic incident")
            body = {
                "model": self.configuration.deployment, "max_completion_tokens": 16,
                "tool_choice": "none", "store": False,
                "messages": [
                    {"role": "system", "content": self.configuration.instructions},
                    {"role": "user", "content": "Synthetic incident"},
                ],
            }
            request = httpx2.Request(
                "POST", f"{self.configuration.endpoint}/openai/deployments/"
                f"{self.configuration.deployment}/chat/completions"
                f"?api-version={self.configuration.api_version}",
                json=body, headers={"authorization": f"Bearer {self.identity.value}"},
            )
            await guard(request)
            with self.assertRaises(RuntimeDenied):
                await guard(request)
            for changes in (
                {"store": True}, {"tools": [{"type": "function"}]},
                {"max_completion_tokens": 999}, {"model": "wrong"},
            ):
                bad = httpx2.Request(
                    "POST", str(request.url), json={**body, **changes},
                    headers=request.headers,
                )
                with self.assertRaises(RuntimeDenied):
                    await _RequestGuard(self.configuration, "Synthetic incident")(bad)
        asyncio.run(check())


if __name__ == "__main__":
    unittest.main()
