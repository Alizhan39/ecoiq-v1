from datetime import datetime, timezone
from hashlib import sha256
from unittest import TestCase

from ecoiq_os.independent_trust import verify_review, trust_report
from ecoiq_os.scientific_preservation import canonical


class TrustTests(TestCase):
    def setUp(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        self.key = Ed25519PrivateKey.generate()
        public = self.key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        self.now = datetime(2026,12,8,tzinfo=timezone.utc)
        self.registry = {"valid_until":"2027-01-01T00:00:00+00:00","experts":{
            "reviewer":{"active":True,"roles":["scientific"],"projects":["p1"],
            "qualification_reference":"synthetic fixture","qualification_checked":True,
            "qualification_valid_until":"2027-01-01T00:00:00+00:00",
            "independence_reviewed_projects":["p1"],"keys":{"k1":{
                "public_key_hex":public,"revoked_at":None,
                "valid_from":"2026-01-01T00:00:00+00:00",
                "valid_until":"2027-01-01T00:00:00+00:00"}}}}}
        self.receipt = {"purpose":"ecoiq-independent-review-v1","subject_sha256":"a"*64,
            "project_id":"p1","submitter_id":"author","reviewer_id":"reviewer",
            "role":"scientific","key_id":"k1","conflict_disclosure":"none_declared",
            "issued_at":"2026-12-07T00:00:00+00:00","expires_at":"2026-12-31T00:00:00+00:00",
            "outcome":"accepted_for_research","report_sha256":"b"*64}

    def verify(self, **overrides):
        signature=self.key.sign(canonical(self.receipt))
        args=dict(registry=self.registry,
            trusted_registry_sha256=sha256(canonical(self.registry)).hexdigest(),
            subject_sha256="a"*64,project_id="p1",submitter_id="author",role="scientific",
            timestamp_token=b"synthetic",authenticate_timestamp=lambda token,imprint:self.now,
            now=self.now)
        return verify_review(self.receipt,signature,**(args | overrides))

    def test_valid_and_missing_roles(self):
        result=self.verify()
        self.assertTrue(result["signature_valid"])
        report=trust_report((result,),subject_sha256="a"*64)
        self.assertEqual(len(report["missing_roles"]),3)
        self.assertFalse(report["production_ready"])

    def test_revoked_key(self):
        self.registry["experts"]["reviewer"]["keys"]["k1"]["revoked_at"]=self.now.isoformat()
        with self.assertRaises(ValueError):
            self.verify()

    def test_wrong_scope_conflict_and_timestamp(self):
        for args in ({"project_id":"p2"},{"trusted_registry_sha256":"c"*64},
                     {"authenticate_timestamp":lambda token,imprint:None}):
            with self.assertRaises(ValueError):
                self.verify(**args)
        self.receipt["conflict_disclosure"]="declared"
        with self.assertRaises(ValueError):
            self.verify()

    def test_signature_tamper(self):
        from cryptography.exceptions import InvalidSignature
        signature=self.key.sign(canonical(self.receipt))
        self.receipt["report_sha256"]="c"*64
        with self.assertRaises(InvalidSignature):
            verify_review(self.receipt,signature,registry=self.registry,
                trusted_registry_sha256=sha256(canonical(self.registry)).hexdigest(),
                subject_sha256="a"*64,project_id="p1",submitter_id="author",role="scientific",
                timestamp_token=b"synthetic",authenticate_timestamp=lambda token,imprint:self.now,
                now=self.now)
