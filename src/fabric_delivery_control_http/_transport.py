"""Concrete bounded HTTP only; durable admission/once-intent stays external."""

from __future__ import annotations

from dataclasses import asdict
import json
import re
import time
from typing import Callable, TYPE_CHECKING
from urllib.parse import quote

from fabric_delivery_control_dispatch import (
    DispatchContract, FixedRequest, FixedResponse, RunLinkTransportError, dispatch_body,
)
from fabric_delivery_control_dispatch._run_link import _headers

if TYPE_CHECKING:
    from fabric_delivery_core.github_approval import GitHubInstallationToken


def _deny(condition: bool, reason: str) -> None:
    if not condition:
        raise RunLinkTransportError(reason)


class FixedControlHTTPTransport:
    """Privileged explicit provider adapter, not admission or an authority.

    Use only behind existing RunLinkStore durable intents. Direct send() calls
    have no once-only dedupe. App/provider/clock/host provenance stays external.
    """

    def __init__(
        self, contract: DispatchContract,
        token_provider: Callable[[], GitHubInstallationToken],
        *, clock: Callable[[], int] | None = None,
    ) -> None:
        _deny(type(contract) is DispatchContract and callable(token_provider), "control_transport_config_denied")
        _deny(clock is None or callable(clock), "control_transport_config_denied")
        try:
            self._contract = DispatchContract(**asdict(contract))
        except (TypeError, ValueError):
            raise RunLinkTransportError("control_transport_config_denied") from None
        try:
            import requests
        except ModuleNotFoundError:
            raise RunLinkTransportError("control_transport_dependency_unavailable") from None
        self._requests = requests
        self._provider = token_provider
        self._clock = clock or (lambda: time.time_ns() // 1_000_000_000)
        self._session = requests.Session()
        self._session.trust_env = False
        self._session.auth = None
        self._session.headers.clear()
        self._session.adapters.clear()
        self._session.mount("https://api.github.com/", requests.adapters.HTTPAdapter(max_retries=0))
        self._closed = False

    def __enter__(self) -> FixedControlHTTPTransport:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._closed = True
        self._session.close()

    def _validate(self, request: FixedRequest) -> None:
        _deny(not self._closed and type(request) is FixedRequest, "control_transport_request_denied")
        _deny(type(request.url) is str, "control_transport_request_denied")
        _deny(request.method in ("GET", "POST") and request.headers == _headers(request.method == "POST"), "control_transport_request_denied")
        contract = self._contract
        route = "https://api.github.com/repos/" + quote(contract.repository_owner, safe="") + "/" + quote(contract.repository_name, safe="")
        if request.method == "GET":
            allowed = {
                route, route + "/actions/workflows/" + str(contract.workflow_id),
                route + "/contents/" + quote(contract.workflow_path, safe="/") + "?ref=" + contract.workflow_commit,
                route + "/git/ref/heads/" + quote(contract.branch, safe="/"),
            }
            known_run = re.fullmatch(re.escape(route) + r"/actions/runs/([1-9][0-9]{0,18})", request.url) if type(request.url) is str else None
            _deny(request.body is None and (request.url in allowed or (
                known_run is not None and int(known_run.group(1)) < 2**63
            )), "control_transport_request_denied")
            return
        _deny(request.url == route + "/actions/workflows/" + str(contract.workflow_id) + "/dispatches", "control_transport_request_denied")
        _deny(type(request.body) is bytes and len(request.body) <= 4096, "control_transport_request_denied")
        try:
            parsed = json.loads(request.body)
            opaque = parsed["inputs"][contract.correlation_input]
            _deny(request.body == dispatch_body(contract, opaque), "control_transport_request_denied")
        except (KeyError, TypeError, ValueError, UnicodeError, RecursionError):
            raise RunLinkTransportError("control_transport_request_denied") from None

    def _now(self) -> int:
        try:
            now = self._clock()
        except Exception:
            raise RunLinkTransportError("control_transport_clock_unavailable") from None
        _deny(type(now) is int and 0 <= now < 2**63, "control_transport_clock_unavailable")
        return now

    def _window(self, started: int, expires: int) -> None:
        now = self._now()
        _deny(started <= now < min(started + 30, expires), "control_transport_window_denied")

    def send(self, request: FixedRequest) -> FixedResponse:
        """Send one allowlisted call; never follow a redirect or retry."""
        self._validate(request)
        from fabric_delivery_core.github_approval import GitHubInstallationToken
        started = self._now()
        try:
            token = self._provider()
        except Exception:
            raise RunLinkTransportError("control_transport_auth_unavailable") from None
        _deny(type(token) is GitHubInstallationToken, "control_transport_auth_unavailable")
        try:
            token = GitHubInstallationToken(token.value, token.expires_at)
        except (TypeError, ValueError):
            raise RunLinkTransportError("control_transport_auth_unavailable") from None
        _deny(len(token.value) <= 4096, "control_transport_auth_unavailable")
        self._window(started, token.expires_at)
        self._session.cookies.clear()
        headers = dict(request.headers)
        headers["Authorization"] = "Bearer " + token.value
        try:
            with self._session.request(
                request.method, request.url, headers=headers, data=request.body,
                timeout=(5, 20), allow_redirects=False, stream=True, verify=True,
            ) as response:
                self._window(started, token.expires_at)
                _deny(response.url == request.url, "control_transport_response_denied")
                raw_headers = tuple(response.raw.headers.items())
                _deny(len(raw_headers) <= 256, "control_transport_response_denied")
                selected = []
                for name, value in raw_headers:
                    _deny(type(name) is str and type(value) is str and len(name) <= 256 and len(value) <= 8192, "control_transport_response_denied")
                    if name.lower() in ("content-type", "x-github-api-version-selected"):
                        selected.append((name, value))
                content = bytearray()
                for chunk in response.iter_content(chunk_size=65536):
                    self._window(started, token.expires_at)
                    _deny(type(chunk) is bytes and len(content) + len(chunk) <= 1_048_576, "control_transport_response_denied")
                    content.extend(chunk)
                self._window(started, token.expires_at)
                return FixedResponse(response.status_code, response.url, tuple(selected), bytes(content))
        except self._requests.RequestException:
            raise RunLinkTransportError("control_transport_http_unavailable") from None
        finally:
            self._session.cookies.clear()
