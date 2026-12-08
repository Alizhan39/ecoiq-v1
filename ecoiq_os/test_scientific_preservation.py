from datetime import date
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ecoiq_os.scientific_preservation import (
    REQUIRED_ROLES, build_manifest, canonical, verify_manifest, verify_signature,
)


class PreservationTests(TestCase):
    def test_manifest_and_corruption(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            entries={role:role+".json" for role in REQUIRED_ROLES}
            for role,name in entries.items():
                (root/name).write_bytes(role.encode())
            manifest=build_manifest(root,entries,snapshot_sha256=sha256(b"snapshot").hexdigest(),
                                    created_on=date.today(),retention_years=25)
            trusted=sha256(canonical(manifest)).hexdigest()
            self.assertTrue(verify_manifest(root,manifest,trusted_manifest_sha256=trusted)["bytes_verified"])
            (root/entries["evaluator"]).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                verify_manifest(root,manifest,trusted_manifest_sha256=trusted)

    def test_paths(self):
        with TemporaryDirectory() as tmp:
            from ecoiq_os.scientific_preservation import file_identity
            with self.assertRaises(ValueError):
                file_identity(tmp,"../secret")

    def test_signature(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        from cryptography.exceptions import InvalidSignature
        key=Ed25519PrivateKey.generate()
        public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
        message=b"synthetic review receipt"
        signature=key.sign(message)
        self.assertTrue(verify_signature(message,signature,public)["signature_valid"])
        with self.assertRaises(InvalidSignature):
            verify_signature(b"changed",signature,public)
