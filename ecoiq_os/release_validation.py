"""Release evidence gate: explicit missing evidence blocks readiness."""
from dataclasses import dataclass
from datetime import date
from ecoiq_os.research_contract import digest, required

REQUIRED = (
    "integrated_backend_ci","frontend_build_browser_ci","dependency_security",
    "secret_scan","database_restore","authorization_isolation","resource_limits",
    "scientific_reference_validation","independent_scientific_review",
    "quran_corpus_authentication","independent_scholar_review","data_licensing",
    "production_smoke","performance_baseline","rollback_rehearsal",
)


@dataclass(frozen=True)
class ReleaseEvidence:
    check: str
    commit_sha: str
    artifact_sha256: str
    reviewer: str
    reviewed_on: date
    expires_on: date
    passed: bool

    def __post_init__(self):
        required(self.reviewer)
        if self.check not in REQUIRED or type(self.passed) is not bool:
            raise ValueError("Unknown check or invalid outcome")
        for value,length in ((self.commit_sha,40),(self.artifact_sha256,64)):
            if not isinstance(value,str) or len(value)!=length or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("Exact digest required")
        if type(self.reviewed_on) is not date or type(self.expires_on) is not date or self.reviewed_on>self.expires_on:
            raise ValueError("Invalid review dates")


def release_report(commit_sha, records, *, as_of=None):
    if not isinstance(commit_sha,str) or len(commit_sha)!=40 or any(c not in "0123456789abcdef" for c in commit_sha):
        raise ValueError("Exact commit required")
    today=date.today() if as_of is None else as_of
    if type(today) is not date:
        raise ValueError("Date required")
    rows={}
    for record in records:
        if not isinstance(record,ReleaseEvidence) or record.check in rows:
            raise ValueError("Unique validated evidence required")
        rows[record.check]=record
    checks={}
    for check in REQUIRED:
        row=rows.get(check)
        checks[check]="MISSING" if row is None else (
            "WRONG_COMMIT" if row.commit_sha!=commit_sha else
            "STALE_OR_FUTURE" if not row.reviewed_on<=today<=row.expires_on else
            "DECLARED_PASS" if row.passed else "FAILED")
    payload={"commit_sha":commit_sha,"as_of":today.isoformat(),"checks":checks,
             "artifact_hashes":{k:r.artifact_sha256 for k,r in rows.items()}}
    return payload | {"report_sha256":digest(payload),
        "all_declared_checks_pass":all(v=="DECLARED_PASS" for v in checks.values()),
        "evidence_independently_authenticated":False,"production_ready":False,
        "deployment_authorized":False,"publication_authorized":False}
