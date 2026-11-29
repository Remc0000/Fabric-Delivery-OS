import base64
import csv
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_offline_release.py"
spec = importlib.util.spec_from_file_location("offline_release_verification", SCRIPT)
verification = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verification)


class OfflineReleaseVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def wheel(self, name="fabric_delivery_core/example.py", *, bad_record=False):
        data = b"synthetic offline fixture"
        record = "fabric_delivery_core-0.1.0.dist-info/RECORD"
        encoded = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        rows = [[name, "sha256=" + ("bad" if bad_record else encoded), str(len(data))], [record, "", ""]]
        text = io.StringIO()
        csv.writer(text).writerows(rows)
        path = self.root / "fixture.whl"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(name, data)
            archive.writestr(record, text.getvalue())
        return path, verification.digest(path.read_bytes())

    def deny(self, call, reason):
        with self.assertRaises(verification.VerificationDenied) as caught:
            call()
        self.assertEqual(str(caught.exception), reason)

    def test_wrong_expected_hash_denies_without_adopting_wheel_bytes(self):
        path, digest = self.wheel()
        self.assertEqual(len(verification.wheel_bytes(path, digest)), 2)
        wrong = ("0" if digest[0] != "0" else "1") + digest[1:]
        self.deny(lambda: verification.wheel_bytes(path, wrong), "verification_hash_denied")

    def test_duplicate_archive_member_denied_even_with_matching_archive_hash(self):
        path, _ = self.wheel()
        with zipfile.ZipFile(path, "a") as archive:
            archive.writestr("additional.py", b"one")
            with self.assertWarns(UserWarning):
                archive.writestr("additional.py", b"two")
        self.deny(
            lambda: verification.wheel_bytes(path, verification.digest(path.read_bytes())),
            "verification_wheel_denied",
        )

    def test_record_tamper_denied_despite_matching_outer_hash(self):
        path, digest = self.wheel(bad_record=True)
        self.deny(lambda: verification.wheel_bytes(path, digest), "verification_wheel_denied")

    def test_archive_traversal_absolute_and_stream_names_are_denied_without_extraction(self):
        for name in ("../outside.py", "/outside.py", "package\\outside.py", "package/file.py:stream"):
            with self.subTest(name=name):
                path, digest = self.wheel(name)
                self.deny(lambda: verification.wheel_bytes(path, digest), "verification_wheel_denied")
                self.assertEqual({path.name for path in self.root.iterdir()}, {"fixture.whl"})

    def test_existing_evidence_and_root_paths_are_refused_without_modification(self):
        sentinel = self.root / "existing.log"
        sentinel.write_bytes(b"must-not-adopt")
        self.deny(lambda: verification.ordinary(self.root, new=True), "verification_evidence_exists")
        self.deny(lambda: verification.ordinary(Path("D:\\")), "verification_path_denied")
        self.assertEqual(sentinel.read_bytes(), b"must-not-adopt")


if __name__ == "__main__":
    unittest.main()
