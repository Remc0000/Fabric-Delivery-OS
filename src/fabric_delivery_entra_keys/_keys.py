"""Fixed commercial-tenant Microsoft v2 public key observation only."""

from __future__ import annotations

from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from importlib.metadata import PackageNotFoundError, version
import re
import time
from typing import Callable

from fabric_delivery_operator_access import OperatorAccessDenied, OperatorSigningKey
from fabric_delivery_operator_access._verifier import _canonical, _decode, _digest, _guid, _json


class EntraKeyDenied(ValueError):
    """Closed nonsecret refusal; no remote body, identifiers or URL."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise EntraKeyDenied(reason)


@dataclass(frozen=True)
class EntraKeySnapshot:
    """Observed public pins, not an authenticated policy or token identity."""

    tenant_digest: str
    keys: tuple[OperatorSigningKey, ...]
    snapshot_digest: str
    created_at: int
    expires_at: int

    @property
    def execution_enabled(self) -> bool:
        return False

    def to_json(self) -> str:
        return _canonical({
            "tenant_digest": self.tenant_digest, "snapshot_digest": self.snapshot_digest,
            "created_at": self.created_at, "expires_at": self.expires_at,
            "key_digests": [_digest(_canonical({"kid": key.kid, "spki_digest": _digest(key.spki)}))
                            for key in self.keys],
            "execution_enabled": False,
            "unknown": ["host_TLS_and_clock_health", "accepted_operator_policy",
                        "live_registration_consent", "browser_admission_and_GitHub_mapping",
                        "WebAuthn_custody", "issuer_and_live_acceptance"],
        }).decode()


class FixedEntraKeyClient:
    """Explicit anonymous four-read observer; no cache, tokens or admission."""

    def __init__(
        self, tenant_id: str, *, clock: Callable[[], int] | None = None,
        max_key_age_seconds: int = 300, clock_uncertainty_seconds: int = 1,
    ) -> None:
        _require(_guid(tenant_id), "entra_keys_config_denied")
        _require(clock is None or callable(clock), "entra_keys_config_denied")
        _require(type(max_key_age_seconds) is int and 1 <= max_key_age_seconds <= 300, "entra_keys_config_denied")
        _require(type(clock_uncertainty_seconds) is int and 0 <= clock_uncertainty_seconds <= 5, "entra_keys_config_denied")
        try:
            import requests
        except ModuleNotFoundError:
            raise EntraKeyDenied("entra_keys_dependency_unavailable") from None
        self._requests = requests
        self._tenant = tenant_id
        self._issuer = "https://login.microsoftonline.com/" + tenant_id + "/v2.0"
        self._metadata_url = self._issuer + "/.well-known/openid-configuration"
        self._jwks_url = "https://login.microsoftonline.com/" + tenant_id + "/discovery/v2.0/keys"
        self._clock = clock or (lambda: time.time_ns() // 1_000_000_000)
        self._max_age, self._uncertainty = max_key_age_seconds, clock_uncertainty_seconds
        self._session = requests.Session()
        self._session.trust_env = False
        self._session.auth = None
        self._session.headers.clear()
        for adapter in self._session.adapters.values():
            adapter.close()
        self._session.adapters.clear()
        self._session.mount("https://login.microsoftonline.com/", requests.adapters.HTTPAdapter(max_retries=0))
        self._closed = False

    def __enter__(self) -> FixedEntraKeyClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._closed = True
        self._session.close()

    def _now(self) -> int:
        try:
            now = self._clock()
        except Exception:
            raise EntraKeyDenied("entra_keys_clock_unavailable") from None
        _require(type(now) is int and 0 <= now < 2**63, "entra_keys_clock_unavailable")
        return now

    def _window(self, started: int) -> int:
        now = self._now()
        _require(started <= now < started + 30, "entra_keys_window_denied")
        return now

    def _read(self, url: str, started: int) -> tuple[dict, str, int]:
        _require(not self._closed and url in (self._metadata_url, self._jwks_url), "entra_keys_request_denied")
        self._window(started)
        self._session.cookies.clear()
        try:
            with self._session.request(
                "GET", url, headers={"Accept": "application/json", "Cache-Control": "no-cache",
                                     "User-Agent": "fabric-delivery-entra-keys"},
                timeout=(5, 15), allow_redirects=False, stream=True, verify=True,
            ) as response:
                observed = self._window(started)
                _require(type(response.status_code) is int and response.status_code == 200 and response.url == url,
                         "entra_keys_response_denied")
                raw_headers = tuple(response.raw.headers.items())
                _require(len(raw_headers) <= 256, "entra_keys_response_denied")
                selected = {}
                for name, value in raw_headers:
                    _require(type(name) is str and type(value) is str and len(name) <= 256 and len(value) <= 8192,
                             "entra_keys_response_denied")
                    if name.lower() in ("content-type", "date", "age"):
                        _require(name.lower() not in selected, "entra_keys_response_denied")
                        selected[name.lower()] = value
                _require(selected.get("content-type", "").split(";", 1)[0].strip().lower() == "application/json",
                         "entra_keys_response_denied")
                try:
                    issued = parsedate_to_datetime(selected.get("date", ""))
                    age = selected.get("age", "0")
                    _require(issued.tzinfo is not None and re.fullmatch(r"[0-9]{1,9}", age) is not None,
                             "entra_keys_stale")
                    stamp = int(issued.timestamp())
                    _require(0 <= stamp <= observed + self._uncertainty, "entra_keys_stale")
                    expires = min(stamp + self._max_age, observed + self._max_age - int(age)) - self._uncertainty
                except (TypeError, ValueError, OverflowError):
                    raise EntraKeyDenied("entra_keys_stale") from None
                _require(observed + self._uncertainty < expires, "entra_keys_stale")
                content = bytearray()
                for chunk in response.iter_content(chunk_size=16384):
                    now = self._window(started)
                    _require(now + self._uncertainty < expires, "entra_keys_stale")
                    _require(type(chunk) is bytes and len(content) + len(chunk) <= 262144, "entra_keys_response_denied")
                    content.extend(chunk)
                _require(self._window(started) + self._uncertainty < expires, "entra_keys_stale")
                try:
                    data = _json(bytes(content))
                except OperatorAccessDenied:
                    raise EntraKeyDenied("entra_keys_metadata_denied") from None
                return data, _digest(bytes(content)), expires
        except self._requests.RequestException:
            raise EntraKeyDenied("entra_keys_http_unavailable") from None
        finally:
            self._session.cookies.clear()

    def _document(self, data: dict) -> tuple[str, str]:
        _require(data.get("issuer") == self._issuer and data.get("jwks_uri") == self._jwks_url,
                 "entra_keys_metadata_denied")
        return self._issuer, self._jwks_url

    def _select(self, data: dict, kids: tuple[str, ...]) -> tuple[OperatorSigningKey, ...]:
        _require(type(data.get("keys")) is list and 1 <= len(data["keys"]) <= 32, "entra_keys_metadata_denied")
        try:
            _require(version("cryptography") == "50.0.2", "entra_keys_dependency_unavailable")
        except PackageNotFoundError:
            raise EntraKeyDenied("entra_keys_dependency_unavailable") from None
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        seen, chosen = set(), {}
        for entry in data["keys"]:
            _require(type(entry) is dict, "entra_keys_metadata_denied")
            kid = entry.get("kid")
            _require(type(kid) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", kid) is not None and kid not in seen,
                     "entra_keys_metadata_denied")
            seen.add(kid)
            _require(entry.get("kty") == "RSA" and entry.get("use") == "sig"
                     and entry.get("alg", "RS256") == "RS256" and entry.get("key_ops", ["verify"]) == ["verify"]
                     and not set(entry) & {"d", "p", "q", "dp", "dq", "qi", "oth", "jku", "x5u"},
                     "entra_keys_metadata_denied")
            if kid not in kids:
                continue
            template = "https://login.microsoftonline.com/{tenantid}/v2.0"
            _require(entry.get("issuer") in (self._issuer, template), "entra_keys_issuer_denied")
            _require(type(entry.get("n")) is str and 1 <= len(entry["n"]) <= 684
                     and type(entry.get("e")) is str and 1 <= len(entry["e"]) <= 8, "entra_keys_metadata_denied")
            try:
                modulus, exponent = _decode(entry["n"], 512), _decode(entry["e"], 4)
                _require(256 <= len(modulus) <= 512 and modulus[0] != 0 and exponent == b"\x01\x00\x01",
                         "entra_keys_metadata_denied")
                number = int.from_bytes(modulus, "big")
                _require(2048 <= number.bit_length() <= 4096 and number % 2 == 1, "entra_keys_metadata_denied")
                key = rsa.RSAPublicNumbers(65537, number).public_key()
                spki = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
            except (OperatorAccessDenied, ValueError, TypeError):
                raise EntraKeyDenied("entra_keys_metadata_denied") from None
            chosen[kid] = OperatorSigningKey(kid, spki)
        _require(set(chosen) == set(kids), "entra_keys_unknown_key")
        pins = tuple(chosen[kid] for kid in sorted(kids))
        _require(len({key.spki for key in pins}) == len(pins), "entra_keys_metadata_denied")
        return pins

    def fetch_keys(self, kids: tuple[str, ...]) -> EntraKeySnapshot:
        """Observe exact selected public keys; do not authenticate a policy."""
        _require(not self._closed and type(kids) is tuple and 1 <= len(kids) <= 8,
                 "entra_keys_request_denied")
        _require(all(type(kid) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", kid) for kid in kids)
                 and len(set(kids)) == len(kids), "entra_keys_request_denied")
        started = self._now()
        first, first_hash, a = self._read(self._metadata_url, started)
        binding = self._document(first)
        keys, keys_hash, b = self._read(self._jwks_url, started)
        pins = self._select(keys, kids)
        second_keys, second_hash, c = self._read(self._jwks_url, started)
        _require(self._select(second_keys, kids) == pins, "entra_keys_drift")
        second, last_hash, d = self._read(self._metadata_url, started)
        _require(self._document(second) == binding, "entra_keys_drift")
        expires = min(a, b, c, d)
        _require(self._window(started) + self._uncertainty < expires, "entra_keys_stale")
        tenant_digest = _digest(b"FDO/entra-key-tenant/v1\0" + self._tenant.encode())
        snapshot = _digest(_canonical({
            "tenant_digest": tenant_digest, "documents": [first_hash, keys_hash, second_hash, last_hash],
            "keys": [{"kid": key.kid, "spki_digest": _digest(key.spki)} for key in pins],
            "created_at": started, "expires_at": expires,
        }))
        return EntraKeySnapshot(tenant_digest, pins, snapshot, started, expires)
