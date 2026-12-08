"""Offline archive manifest and byte verification. Never grants research approval."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path

HORIZONS = (5, 10, 25, 50, 100)
REQUIRED_ROLES = frozenset(("snapshot","evaluator","runtime_manifest","dependency_lock","review_receipt"))
MAX_FILE_BYTES = 1024**3


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",",":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def file_identity(root, name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_./-]{0,199}",name):
        raise ValueError("Safe relative archive filename required")
    if any(p in ("",".","..") for p in name.split("/")):
        raise ValueError("Unsafe archive path")
    root=Path(root).resolve(strict=True)
    path=root/name
    if path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError("Regular non-symlink file required")
    h=hashlib.sha256()
    size=0
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            size+=len(chunk)
            if size>MAX_FILE_BYTES:
                raise ValueError("Archive file exceeds budget")
            h.update(chunk)
    return {"path":name,"bytes":size,"sha256":h.hexdigest()}


def build_manifest(root, entries, *, snapshot_sha256, created_on, retention_years):
    if (not isinstance(snapshot_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",snapshot_sha256)
            or type(created_on) is not date or created_on>date.today()
            or type(retention_years) is not int or retention_years not in HORIZONS):
        raise ValueError("Explicit archive identity and retention target required")
    if not isinstance(entries,dict) or set(entries)!=REQUIRED_ROLES or len(set(entries.values()))!=len(entries):
        raise ValueError("Complete unique artifact roles required")
    artifacts={role:file_identity(root,name) for role,name in sorted(entries.items())}
    # The snapshot artifact must be the canonical JSON bytes of the original payload.
    if artifacts["snapshot"]["sha256"]!=snapshot_sha256:
        raise ValueError("Snapshot digest mismatch")
    return {"schema":"ecoiq_preservation_v1","snapshot_sha256":snapshot_sha256,
            "created_on":created_on.isoformat(),"retention_target_years":retention_years,
            "artifacts":artifacts,"publication_authorized":False}


def verify_manifest(root, manifest, *, trusted_manifest_sha256):
    if hashlib.sha256(canonical(manifest)).hexdigest()!=trusted_manifest_sha256:
        raise ValueError("Manifest digest mismatch")
    expected=build_manifest(root,{k:v["path"] for k,v in manifest["artifacts"].items()},
        snapshot_sha256=manifest["snapshot_sha256"],
        created_on=date.fromisoformat(manifest["created_on"]),
        retention_years=manifest["retention_target_years"])
    if expected!=manifest:
        raise ValueError("Archive artifact mismatch")
    return {"bytes_verified":True,"runtime_replay_verified":False,
            "storage_lock_verified":False,"independent_review_verified":False}


def verify_signature(message, signature, trusted_public_key):
    """Ed25519 using externally authenticated key; no key enrollment here."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if not isinstance(message,bytes) or len(message)>1024*1024:
        raise ValueError("Bounded exact signed bytes required")
    Ed25519PublicKey.from_public_bytes(trusted_public_key).verify(signature,message)
    return {"signature_valid":True,"identity_verified_by_this_module":False,
            "independence_verified":False,"publication_authorized":False}
