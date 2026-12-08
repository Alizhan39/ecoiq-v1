"""Offline verification of signed expert reviews against a trusted registry.

The registry must be supplied by a trusted operator, not a requesting client.
No identity enrollment, external timestamp service or publication authority.
"""
from datetime import datetime, timezone
from hashlib import sha256
import re

from ecoiq_os.scientific_preservation import canonical, verify_signature

ROLES = ("scientific", "scholarly", "archive_audit", "replay")
PURPOSE = "ecoiq-independent-review-v1"


def _hash(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("SHA256 required")


def _time(value):
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() is None:
        raise ValueError("Timezone required")
    return stamp.astimezone(timezone.utc)


def verify_review(receipt, signature, *, registry, trusted_registry_sha256,
                  subject_sha256, project_id, submitter_id, role,
                  timestamp_token, authenticate_timestamp, now=None):
    """Validate current eligibility and exact signed scope.

    Timestamp callback must independently verify a trusted token and imprint;
    it returns the authenticated UTC timestamp, never an asserted receipt date.
    """
    _hash(subject_sha256)
    _hash(trusted_registry_sha256)
    if sha256(canonical(registry)).hexdigest() != trusted_registry_sha256:
        raise ValueError("Untrusted registry")
    if role not in ROLES or receipt.get("purpose") != PURPOSE:
        raise ValueError("Invalid review purpose")
    if (receipt.get("subject_sha256") != subject_sha256
            or receipt.get("project_id") != project_id
            or receipt.get("role") != role
            or receipt.get("submitter_id") != submitter_id):
        raise ValueError("Review scope mismatch")
    reviewer = receipt["reviewer_id"]
    if reviewer == submitter_id:
        raise ValueError("Self review")
    expert = registry["experts"][reviewer]
    if (expert["active"] is not True or role not in expert["roles"]
            or project_id not in expert["projects"]
            or not expert["qualification_reference"].strip()
            or expert["qualification_checked"] is not True):
        raise ValueError("Expert not eligible")
    if (receipt.get("conflict_disclosure") != "none_declared"
            or project_id not in expert["independence_reviewed_projects"]):
        raise ValueError("Conflict or independence not cleared")
    key = expert["keys"][receipt["key_id"]]
    if key["revoked_at"] is not None:
        raise ValueError("Revoked key")
    current = now if now is not None else datetime.now(timezone.utc)
    if current.utcoffset() is None:
        raise ValueError("Timezone required")
    issued = _time(receipt["issued_at"])
    expiry = _time(receipt["expires_at"])
    if not (_time(key["valid_from"]) <= issued <= current < expiry
            <= _time(key["valid_until"])
            and current < _time(expert["qualification_valid_until"])
            and current < _time(registry["valid_until"])):
        raise ValueError("Expired or future evidence")
    if receipt.get("outcome") != "accepted_for_research":
        raise ValueError("Review not accepted")
    _hash(receipt["report_sha256"])
    message = canonical(receipt)
    verify_signature(message, signature, bytes.fromhex(key["public_key_hex"]))
    imprint = sha256(message + signature).hexdigest()
    if not callable(authenticate_timestamp):
        raise ValueError("Trusted timestamp verifier required")
    timestamp = authenticate_timestamp(timestamp_token, imprint)
    if (not isinstance(timestamp, datetime) or timestamp.utcoffset() is None
            or not issued <= timestamp <= current or timestamp >= expiry):
        raise ValueError("Invalid trusted timestamp")
    return {"reviewer_id": reviewer, "role":role, "subject_sha256":subject_sha256,
            "receipt_sha256":sha256(message).hexdigest(),
            "registry_sha256":trusted_registry_sha256,
            "timestamp":timestamp.isoformat(), "signature_valid":True,
            "eligible_under_supplied_registry":True,
            "publication_authorized":False,"implementation_authorized":False}


def trust_report(verified, *, subject_sha256):
    """Summary of trusted verifier outputs; not an authentication endpoint."""
    _hash(subject_sha256)
    if not isinstance(verified, tuple) or len(verified)>40:
        raise ValueError("Bounded review collection required")
    roles = {}
    for row in verified:
        if (row["subject_sha256"] != subject_sha256 or row["role"] not in ROLES
                or row["signature_valid"] is not True
                or row["eligible_under_supplied_registry"] is not True):
            raise ValueError("Invalid review result")
        roles.setdefault(row["role"], set()).add(row["reviewer_id"])
    missing = [role for role in ROLES if role not in roles]
    return {"missing_roles":missing,"review_roles_present":not missing,
            "distinct_reviewers":len(set().union(*roles.values())),
            "production_ready":False,"publication_authorized":False,
            "implementation_authorized":False}
