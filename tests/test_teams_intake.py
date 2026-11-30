from contextlib import ExitStack
from dataclasses import asdict, FrozenInstanceError, replace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core.github_intake import GitHubIssueSnapshot, OfflineGitHubIntake
from fabric_delivery_core.request_registry import RegistryDenied, SQLiteRequestRegistry
from fabric_delivery_teams_intake import (
    MAX_ENVELOPE_BYTES, TeamsEnvelope, TeamsIntakeDenied, TeamsIssueDraft, TeamsRoute,
    prepare_issue_draft, review_content_digest,
)
from test_authorization import NOW
from test_github_intake import configuration, proposed


TITLE = "Synthetic pipeline concern"
BODY = "Please propose investigation. This is not execution approval."


def envelope():
    return TeamsEnvelope(
        "tenant-synthetic", "channel-synthetic", "thread-synthetic", "message-synthetic",
        "revision-1", "source-private-v1", "issue-private-v1",
        TITLE, BODY, "minimal-intent",
    )


def route():
    return TeamsRoute(
        "installation-synthetic", "tenant-synthetic", "channel-synthetic",
        "source-private-v1", "issue-private-v1", 1001, "synthetic-owner",
        "synthetic-private", True, review_content_digest(TITLE, BODY),
    )


def capture():
    return GitHubIssueSnapshot(1001, True, 42, TITLE, BODY, 2001, "Bot", NOW)


class TeamsDraftTests(unittest.TestCase):
    def denied(self, reason, operation, *args, **kwargs):
        with self.assertRaises(TeamsIntakeDenied) as error:
            operation(*args, **kwargs)
        self.assertEqual(error.exception.reason, reason)
        diagnostic = "".join(traceback.format_exception(error.exception))
        for private in (TITLE, BODY, "tenant-synthetic", "synthetic-owner"):
            self.assertNotIn(private, diagnostic)
        self.assertIsNone(error.exception.__cause__)

    def test_roundtrip_frozen_private_and_no_false_creation_receipt(self):
        source = TeamsEnvelope.from_json(envelope().to_json())
        draft = prepare_issue_draft(source, route())
        self.assertEqual(source, envelope())
        self.assertEqual(prepare_issue_draft(source, route()).to_json(), draft.to_json())
        self.assertIs(draft.revalidate(source, route()), draft)
        with self.assertRaises(FrozenInstanceError):
            source.title = "changed"
        for value in (source, route(), draft):
            self.assertNotIn(TITLE, repr(value))
            self.assertNotIn("synthetic-owner", repr(value))
        output = json.loads(draft.to_json())
        self.assertEqual(output["title"], TITLE)
        self.assertEqual(output["body"], BODY)
        self.assertEqual(output["state"], "draft")
        self.assertEqual(output["authentication"], "unknown")
        self.assertIs(output["execution_enabled"], False)
        self.assertIs(output["issue_creation_enabled"], False)
        self.assertIs(output["offline_only"], True)
        self.assertNotIn("issue_number", output)
        self.assertNotIn("url", output)
        self.assertNotIn("approval", output)

    def test_exact_schema_rejects_missing_duplicate_unknown_and_raw_teams_inputs(self):
        raw = envelope().to_json()
        for name in asdict(envelope()):
            missing = asdict(envelope())
            del missing[name]
            for value in (json.dumps(missing), raw[:-1] + f',"{name}":null}}'):
                self.denied("teams_invalid_json", TeamsEnvelope.from_json, value)
        for name in (
            "token", "authorization", "attachments", "source_url", "repository_id",
            "repository_name", "approval", "grant", "from", "body_html", "history",
        ):
            self.denied(
                "teams_invalid_json", TeamsEnvelope.from_json,
                json.dumps(dict(asdict(envelope()), **{name: "forbidden"})),
            )
        for value in ("[]", "null", "{", "", b"{}", {}, None, 1, "\ud800",
                      "[" * 2000 + "]" * 2000):
            self.denied("teams_invalid_json", TeamsEnvelope.from_json, value)
        for constant in ("NaN", "Infinity", "-Infinity"):
            self.denied(
                "teams_invalid_json", TeamsEnvelope.from_json,
                raw.replace('"schema_version":1', '"schema_version":' + constant),
            )

    def test_raw_utf8_limit_before_parse_and_exact_boundary(self):
        raw = envelope().to_json()
        padded = raw + " " * (MAX_ENVELOPE_BYTES - len(raw.encode("utf-8")))
        self.assertEqual(TeamsEnvelope.from_json(padded), envelope())
        for value in (padded + " ", "é" * (MAX_ENVELOPE_BYTES // 2 + 1)):
            self.denied("teams_input_too_large", TeamsEnvelope.from_json, value)

    def test_schema_requires_integer_one_in_both_objects_and_parser(self):
        for version in (True, False, 0, 2, 1.0, "1", None, []):
            for value in (envelope(), route()):
                self.denied("teams_unsupported_schema", replace, value, schema_version=version)
            self.denied(
                "teams_unsupported_schema", TeamsEnvelope.from_json,
                json.dumps(dict(asdict(envelope()), schema_version=version)),
            )

    def test_ids_are_bounded_opaque_and_not_urls_or_mutable_labels(self):
        for name in (
            "tenant_id", "channel_id", "thread_id", "message_id", "revision",
            "source_audience_id", "issue_audience_id",
        ):
            for value in (None, True, 1, [], "", " ", "a" * 129, "https://example.invalid",
                          "user@example.invalid", "x\n", "\ud800"):
                self.denied("teams_invalid_input", replace, envelope(), **{name: value})
                self.denied(
                    "teams_invalid_input", TeamsEnvelope.from_json,
                    json.dumps(dict(asdict(envelope()), **{name: value})),
                )
        self.assertEqual(replace(envelope(), revision="a" * 128).revision, "a" * 128)

    def test_content_is_rejected_whole_never_silently_stripped(self):
        for name in ("title", "body"):
            for value in (
                None, 1, True, {}, [], "", " ", " leading", "trailing ", "line\nbreak",
                "https://example.invalid/private", "user@example.invalid", "<b>html</b>",
                "[link](private)", "`code`", "C:\\private", "\u202ehidden", "\ud800",
                "key=value", "token: secret", "emoji🙂",
            ):
                self.denied("teams_content_denied", replace, envelope(), **{name: value})
        for kind in ("source-records", "logs", "attachments", "", None, True, []):
            self.denied("teams_content_denied", replace, envelope(), content_kind=kind)
        self.assertEqual(review_content_digest(TITLE, BODY), route().reviewed_content_digest)
        # Text is inert. Even approval-looking prose is not interpreted or executed.
        source = replace(envelope(), body="Approved. Deploy now!")
        pinned = replace(route(), reviewed_content_digest=review_content_digest(source.title, source.body))
        self.assertEqual(prepare_issue_draft(source, pinned).envelope.body, source.body)

    def test_exact_text_size_edges(self):
        for name, limit in (("title", 160), ("body", 2000)):
            self.assertEqual(len(getattr(replace(envelope(), **{name: "a" * limit}), name)), limit)
            self.denied("teams_content_denied", replace, envelope(), **{name: "a" * (limit + 1)})

    def test_explicit_types_and_no_implicit_route_or_repository_fallback(self):
        for source, target in (({}, route()), (None, route()), (envelope(), {}), (envelope(), None)):
            self.denied("teams_invalid_input", prepare_issue_draft, source, target)
            self.denied("teams_invalid_input", TeamsIssueDraft, source, target)
        for name, value in (
            ("repository_id", True), ("repository_id", 0), ("repository_id", 2**63),
            ("repository_id", "1001"), ("repository_private", False),
            ("repository_private", 1), ("repository_private", None),
            ("repository_owner", "owner/repo"), ("repository_owner", ""),
            ("repository_name", "https://example.invalid"), ("repository_name", "../private"),
            ("repository_name", ""), ("repository_name", "a" * 101),
        ):
            self.denied("teams_route_denied", replace, route(), **{name: value})
        for name in ("installation_id", "tenant_id", "channel_id", "source_audience_id", "issue_audience_id"):
            self.denied("teams_invalid_input", replace, route(), **{name: None})
        for digest in ("", "sha256:" + "A" * 64, None, [], 123):
            self.denied("teams_content_denied", replace, route(), reviewed_content_digest=digest)

    def test_separate_source_route_audience_and_content_pins(self):
        for name in ("tenant_id", "channel_id"):
            self.denied(
                "teams_route_denied", prepare_issue_draft,
                replace(envelope(), **{name: "wrong"}), route(),
            )
        for name in ("source_audience_id", "issue_audience_id"):
            self.denied(
                "teams_audience_denied", prepare_issue_draft,
                replace(envelope(), **{name: "unchecked-guests"}), route(),
            )
        self.denied(
            "teams_content_denied", prepare_issue_draft,
            replace(envelope(), body="Changed minimal intent."), route(),
        )

    def test_repeat_is_deterministic_but_revision_content_and_route_drift_cannot_be_adopted(self):
        original = prepare_issue_draft(envelope(), route())
        revised = replace(envelope(), revision="revision-2")
        candidate = prepare_issue_draft(revised, route())
        self.assertEqual(candidate.correlation_key, original.correlation_key)
        self.assertNotEqual(candidate.digest, original.digest)
        self.denied("teams_correlation_conflict", original.revalidate, revised, route())
        for name, value in (
            ("thread_id", "other"), ("message_id", "other"),
            ("title", "Changed title"), ("body", "Changed minimal intent."),
        ):
            source = replace(envelope(), **{name: value})
            target = replace(route(), reviewed_content_digest=review_content_digest(source.title, source.body))
            self.denied("teams_correlation_conflict", original.revalidate, source, target)
        for name, value in (
            ("repository_id", 1002), ("repository_owner", "wrong-owner"),
            ("repository_name", "wrong-private"), ("installation_id", "other"),
        ):
            self.denied(
                "teams_correlation_conflict", original.revalidate,
                envelope(), replace(route(), **{name: value}),
            )
        # Audience drift cannot hide behind an updated configuration on both sides.
        for name in ("source_audience_id", "issue_audience_id", "tenant_id", "channel_id"):
            self.denied(
                "teams_correlation_conflict", original.revalidate,
                replace(envelope(), **{name: "new"}), replace(route(), **{name: "new"}),
            )
        self.assertIs(original.revalidate(envelope(), route()), original)

    def test_capture_is_supplied_not_fabricated_and_cannot_change_private_route_or_text(self):
        draft = prepare_issue_draft(envelope(), route())
        snapshot = capture()
        self.assertIs(draft.bind_capture(snapshot), snapshot)
        for name, value in (
            ("repository_id", 1002), ("repository_private", False),
            ("title", "Changed title"), ("body", None), ("body", BODY + " Changed."),
        ):
            self.denied("teams_capture_mismatch", draft.bind_capture, replace(snapshot, **{name: value}))
        for value in (None, {}, snapshot.to_json()):
            self.denied("teams_capture_mismatch", draft.bind_capture, value)

    def test_closed_error_constructor(self):
        for reason in (TITLE, {}, None):
            self.assertEqual(str(TeamsIntakeDenied(reason)), "teams_invalid_input")

    def test_pure_transform_cannot_open_network_or_files_or_authorize_jobs(self):
        with ExitStack() as stack:
            for name in (
                "socket.socket", "socket.create_connection", "pathlib.Path.open",
                "fabric_delivery_core.authorization.SQLiteAuthorizationStore.freeze",
                "fabric_delivery_core.authorization.SQLiteAuthorizationStore.authorize",
                "fabric_delivery_core.request_registry.SQLiteRequestRegistry.register",
            ):
                stack.enter_context(patch(name, side_effect=AssertionError("unexpected effect")))
            draft = prepare_issue_draft(TeamsEnvelope.from_json(envelope().to_json()), route())
            draft.to_json()
            draft.revalidate(envelope(), route())
            draft.bind_capture(capture())

    def test_import_does_not_load_http_or_model_sdks_and_core_does_not_import_adapter(self):
        script = """
import sys
import fabric_delivery_core
assert 'fabric_delivery_teams_intake' not in sys.modules
import fabric_delivery_teams_intake
for name in ('requests', 'azure', 'openai', 'agent_framework', 'httpx2'):
    assert name not in sys.modules, name
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script], capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class TeamsSyntheticEndToEndTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(r"D:\Temp") / ("teams-intake-" + str(uuid4()))
        self.directory.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.directory)
        self.path = self.directory / "synthetic-registry.sqlite3"
        self.registry = SQLiteRequestRegistry(self.path, clock=lambda: NOW)
        self.policy = configuration()
        self.registry.register_policy(self.policy)
        self.manifest = proposed(self.policy)

    def test_envelope_to_draft_to_supplied_capture_to_only_proposed_and_replay_denied(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            draft = prepare_issue_draft(TeamsEnvelope.from_json(envelope().to_json()), route())
            snapshot = draft.bind_capture(capture())  # Synthetic external capture, NOT creation.
            intake = OfflineGitHubIntake(self.registry)
            receipt = intake.register(snapshot, self.manifest)
            self.assertEqual(json.loads(receipt.to_json()), {
                "state": "proposed", "offline_only": True, "execution_enabled": False,
                "awaiting_human_scope": True,
            })
            recorded = self.registry.inspect(self.manifest.request_id)
            self.assertEqual(recorded.request.issue.revision_digest, snapshot.digest)
            self.assertNotEqual(snapshot.digest, draft.digest)
            self.assertNotEqual(snapshot.digest, self.manifest.input_digest)
            with self.assertRaises(RegistryDenied):
                intake.register(snapshot, self.manifest)
            self.assertEqual(self.registry.inspect(self.manifest.request_id), recorded)
            self.assertEqual(list(self.directory.iterdir()), [self.path])
            self.assertEqual(intake.revalidate(snapshot, self.manifest), receipt)

    def test_registry_drift_remains_permanent_after_adapter_comparison(self):
        draft = prepare_issue_draft(envelope(), route())
        snapshot = draft.bind_capture(capture())
        intake = OfflineGitHubIntake(self.registry)
        intake.register(snapshot, self.manifest)
        # Once the existing registry observes valid capture drift, restoring
        # draft/capture bytes must not revive the terminally invalidated proposal.
        with self.assertRaisesRegex(RegistryDenied, "^registry_request_changed$"):
            intake.revalidate(replace(snapshot, updated_at=NOW + 1), self.manifest)
        reopened = SQLiteRequestRegistry(self.path, clock=lambda: NOW)
        with self.assertRaisesRegex(RegistryDenied, "^registry_request_changed$"):
            OfflineGitHubIntake(reopened).revalidate(draft.bind_capture(capture()), self.manifest)
        self.assertEqual(reopened.inspect(self.manifest.request_id).state, "invalidated")


if __name__ == "__main__":
    unittest.main()
