"""Optional private stored historical-scope join; no issuer or execution."""

from ._reader import StoredScopeInput, StoredScopeInputDenied, read_stored_scope

__all__ = ["StoredScopeInput", "StoredScopeInputDenied", "read_stored_scope"]
