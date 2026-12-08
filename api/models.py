"""
api/models.py — EcoIQ API key model.

API keys are issued per subscriber tier. The key is a 64-char hex token
stored as SHA-256 hash in the database (never the raw key).

Tiers match the DRF throttle rate names defined in settings.REST_FRAMEWORK.
"""
from __future__ import annotations

import hashlib
import os
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


TIER_CHOICES = [
    ('explorer',      'Explorer    (100 req/day)'),
    ('professional',  'Professional (2,000 req/day)'),
    ('enterprise',    'Enterprise  (50,000 req/day)'),
]

ENVIRONMENT_CHOICES = [
    ('sandbox', 'Sandbox'),
    ('production', 'Production'),
]


class APIScope(models.Model):
    """
    A grantable API capability, e.g. 'companies:read', 'evidence:read',
    'screening:read'. Kept as real rows (not a hard-coded choices list) so
    new scopes can be added without a migration on APIKey itself.
    """
    key = models.SlugField(max_length=60, unique=True)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['key']

    def __str__(self):
        return self.key


def _generate_key() -> str:
    """Return a 64-char hex API key (32 random bytes)."""
    return os.urandom(32).hex()


def _hash_key(raw_key: str) -> str:
    """SHA-256 hash of the raw key."""
    return hashlib.sha256(raw_key.encode()).hexdigest()


class APIKey(models.Model):
    """
    Issued API key for institutional subscribers.

    The raw key is shown ONCE at creation — it is never stored.
    Only the SHA-256 hash is persisted for verification.
    """
    name        = models.CharField(max_length=200, help_text='Descriptive label (client name / purpose)')
    key_hash    = models.CharField(max_length=64, unique=True, editable=False)
    prefix      = models.CharField(max_length=8, editable=False,
                                   help_text='First 8 chars of raw key — for identification in logs')
    tier        = models.CharField(max_length=20, choices=TIER_CHOICES, default='explorer')
    owner       = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='api_keys')
    organisation = models.CharField(max_length=200, blank=True,
                                    help_text='Free-text label — see owner_organisation for the real FK link')

    # ── Commercial platform linkage (added on top of the pre-existing model) ──
    owner_organisation = models.ForeignKey(
        'ecoiq_commerce.Organisation', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='api_keys', help_text='Organisation this key bills/entitles against, if any')
    plan = models.ForeignKey(
        'ecoiq_commerce.Plan', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='api_keys', help_text='Commercial plan governing this key\'s entitlements')
    scopes = models.ManyToManyField(APIScope, blank=True, related_name='keys')
    environment = models.CharField(max_length=10, choices=ENVIRONMENT_CHOICES, default='sandbox')

    notes       = models.TextField(blank=True)

    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    last_used   = models.DateTimeField(null=True, blank=True)
    expires_at  = models.DateTimeField(null=True, blank=True,
                                       help_text='Null = never expires')
    revoked_at  = models.DateTimeField(null=True, blank=True,
                                       help_text='Explicit revocation timestamp — distinct from is_active so '
                                                  'the audit trail shows WHEN a key stopped working, not just that it did')
    rotated_from = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='rotated_to', help_text='The key this one replaced, if rotated')

    # Usage counters (updated by throttle backend)
    total_requests = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'API Key'
        verbose_name_plural = 'API Keys'

    def __str__(self):
        return f'{self.prefix}… ({self.tier}) — {self.name}'

    def revoke(self):
        from django.utils import timezone
        self.is_active = False
        self.revoked_at = timezone.now()
        self.save(update_fields=['is_active', 'revoked_at'])

    def rotate(self) -> tuple['APIKey', str]:
        """
        Revokes this key and issues a replacement with identical tier/owner/
        organisation/scopes/environment/plan. Returns (new_key, raw_key) —
        same one-time-reveal contract as create_key().
        """
        new_key, raw_key = APIKey.create_key(
            name=self.name, tier=self.tier, owner=self.owner,
            owner_organisation=self.owner_organisation, plan=self.plan,
            environment=self.environment, organisation=self.organisation,
            rotated_from=self,
        )
        new_key.scopes.set(self.scopes.all())
        self.revoke()
        return new_key, raw_key

    @classmethod
    def create_key(cls, name: str, tier: str = 'explorer', **kwargs) -> tuple['APIKey', str]:
        """
        Create and return (APIKey instance, raw_key).
        The raw_key is the ONLY time the plain key is available — store it securely.
        """
        raw_key  = _generate_key()
        instance = cls.objects.create(
            name=name,
            tier=tier,
            key_hash=_hash_key(raw_key),
            prefix=raw_key[:8],
            **kwargs,
        )
        return instance, raw_key

    @classmethod
    def verify(cls, raw_key: str) -> 'APIKey | None':
        """Return the active APIKey for a raw key string, or None."""
        from django.utils import timezone
        key_hash = _hash_key(raw_key)
        try:
            key = cls.objects.get(key_hash=key_hash, is_active=True)
        except cls.DoesNotExist:
            return None

        # Check expiry
        if key.expires_at and key.expires_at < timezone.now():
            return None

        # Update last_used asynchronously-ish (non-critical, allowed to fail)
        try:
            cls.objects.filter(pk=key.pk).update(
                last_used=timezone.now(),
                total_requests=models.F('total_requests') + 1,
            )
        except Exception:
            pass

        return key


class APIRequestLog(models.Model):
    """
    Per-request audit trail for commercially-metered endpoints. Populated by
    api.logging_mixin.APIRequestLoggingMixin — applied to the new PART 4
    endpoints (api/commercial_views.py) rather than retrofitted onto every
    pre-existing view, to avoid changing established endpoints' behaviour.
    """
    key = models.ForeignKey(APIKey, on_delete=models.SET_NULL, null=True, blank=True, related_name='request_logs')
    endpoint = models.CharField(max_length=200)
    method = models.CharField(max_length=10)
    status_code = models.PositiveSmallIntegerField()
    response_time_ms = models.PositiveIntegerField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['key', 'created_at'])]

    def __str__(self):
        return f'{self.method} {self.endpoint} -> {self.status_code}'

class ProcessAnalysisRun(models.Model):
    """Immutable-by-API, project-scoped result of a *reported* CSV analysis.

    This is a private diagnostic history, not verified evidence. The original
    CSV, individual observations and source-reference identifiers are not
    stored. Access is enforced in the API using gold_intelligence.access on
    every read and creation; model access is not an organisation-wide grant.
    """

    project = models.ForeignKey(
        'gold_intelligence.GoldProject',
        on_delete=models.PROTECT,
        related_name='process_analysis_runs',
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name='process_analysis_runs',
    )
    case_id = models.CharField(max_length=96)
    domain = models.CharField(max_length=40)
    process_name = models.CharField(max_length=128)
    resource_type = models.CharField(max_length=32)
    period = models.CharField(max_length=7)
    unit = models.CharField(max_length=128)
    # HMAC-keyed file fingerprint (never the plaintext file or a publicly
    # guessable unsalted digest). Used for idempotent imports inside a project.
    file_fingerprint = models.CharField(max_length=64, editable=False)
    summary = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [
            models.UniqueConstraint(
                fields=['project', 'file_fingerprint'],
                name='api_unique_proj_csv_v1',
            ),
        ]
        indexes = [
            models.Index(
                fields=['project', '-created_at'],
                name='api_process_project_time_idx',
            ),
        ]


class ProcessAIReviewCase(models.Model):
    """Human inspection of AI-drafted *questions*, never an implementation approval.

    Created only by a trusted server service, not via a browser-submitted draft.
    Stores bounded questions and exact source quotes, not original documents,
    full model output or provider credentials. RBAC belongs to its views/service.
    """
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending human review'
        ACCEPTED = 'accepted_for_study', 'Accepted as study questions'
        REJECTED = 'rejected', 'Rejected'
        REVISION = 'needs_revision', 'Needs revision'

    project = models.ForeignKey(
        'gold_intelligence.GoldProject', on_delete=models.PROTECT,
        related_name='process_ai_review_cases',
    )
    analysis = models.ForeignKey(
        ProcessAnalysisRun, on_delete=models.PROTECT,
        related_name='ai_review_cases',
    )
    submitted_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name='submitted_ai_reviews',
    )
    reviewed_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.PROTECT,
        related_name='completed_ai_reviews',
    )
    questions = models.JSONField(default=list)
    source_manifest = models.JSONField(default=list)
    # Hash of canonical question+source manifest snapshot, not an authenticity
    # signature or tamper-proof audit log.
    content_sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    reason_code = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [
            models.Index(fields=['project', 'status'], name='api_ai_review_project_status'),
        ]


class ProcessAIReviewEvent(models.Model):
    """Append-only through the application service; not cryptographically immutable."""
    case = models.ForeignKey(
        ProcessAIReviewCase, on_delete=models.PROTECT, related_name='events',
    )
    actor = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name='process_ai_review_events',
    )
    action = models.CharField(max_length=24)
    reason_code = models.CharField(max_length=32, blank=True)
    content_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'pk']


class ProcessAIProcessingReadiness(models.Model):
    """Time-bounded assessment, NOT authorisation to transmit data to an LLM.

    No coupling to the Stage 6 external feature flag; it never enables
    a provider call. Records a reviewer-completed checklist about one analysis.
    """
    project = models.ForeignKey(
        'gold_intelligence.GoldProject', on_delete=models.PROTECT,
        related_name='process_ai_readiness',
    )
    analysis = models.ForeignKey(
        ProcessAnalysisRun, on_delete=models.PROTECT,
        related_name='ai_processing_readiness',
    )
    recorded_by = models.ForeignKey(
        User, on_delete=models.PROTECT,
        related_name='recorded_ai_processing_readiness',
    )
    purpose = models.CharField(max_length=50, default='investigation_questions')
    source_rights_reviewed = models.BooleanField(default=False)
    privacy_reviewed = models.BooleanField(default=False)
    provider_terms_reviewed = models.BooleanField(default=False)
    # Explicitly never represents active transfer permission.
    authorises_external_transfer = models.BooleanField(default=False, editable=False)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']


class ProcessKPIMeasurementClaim(models.Model):
    """Private, append-only-by-service *reported* KPI input tied to one source.

    This does not attest that the value appears in the document, that the
    document is authentic, or that a formula has been approved. A review of
    an EvidenceMemory record's metadata is NOT a measurement verification.
    No public API writes or reads this model in this first stage.
    """

    class ReviewStatus(models.TextChoices):
        REPORTED_NOT_VERIFIED = 'REPORTED_NOT_VERIFIED', 'Reported, not verified'

    project = models.ForeignKey(
        'gold_intelligence.GoldProject', on_delete=models.PROTECT,
        related_name='process_kpi_measurement_claims',
    )
    analysis = models.ForeignKey(
        ProcessAnalysisRun, on_delete=models.PROTECT,
        related_name='kpi_measurement_claims',
    )
    evidence = models.ForeignKey(
        'evidence_memory.EvidenceMemory', on_delete=models.PROTECT,
        related_name='process_kpi_measurement_claims',
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT,
        related_name='created_process_kpi_measurement_claims',
    )
    formula_key = models.CharField(max_length=50)
    input_key = models.CharField(max_length=50)
    value_decimal = models.DecimalField(max_digits=44, decimal_places=18)
    unit = models.CharField(max_length=30)
    period = models.CharField(max_length=7)
    source_chunk_sha256 = models.CharField(max_length=64)
    formula_spec_sha256 = models.CharField(max_length=64)
    review_status = models.CharField(
        max_length=32, choices=ReviewStatus.choices,
        default=ReviewStatus.REPORTED_NOT_VERIFIED, editable=False,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [
            models.Index(
                fields=['project', 'analysis', '-created_at'],
                name='api_kpi_claim_project_run_idx',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(review_status='REPORTED_NOT_VERIFIED'),
                name='api_kpi_claim_never_auto_verif',
            ),
        ]


class ProcessKPIMeasurementReviewEvent(models.Model):
    """Private append-only-by-service human attestation, not proof of independence."""
    claim = models.ForeignKey(ProcessKPIMeasurementClaim, on_delete=models.PROTECT,
                              related_name="measurement_review_events")
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    outcome = models.CharField(max_length=16, choices=[("attested","Attested"),("rejected","Rejected"),("revoked","Revoked")])
    claim_sha256 = models.CharField(max_length=64)
    quote_sha256 = models.CharField(max_length=64, blank=True)
    quote_start = models.PositiveIntegerField(null=True)
    quote_end = models.PositiveIntegerField(null=True)
    qualification_reference = models.CharField(max_length=200)
    conflict_disclosure = models.CharField(max_length=500)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class ProcessKPICalculationSnapshot(models.Model):
    """Private historical candidate calculation; append-only through service."""
    analysis = models.ForeignKey(ProcessAnalysisRun, on_delete=models.PROTECT,
                                 related_name="kpi_calculation_snapshots")
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    supersedes = models.OneToOneField("self", null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="correction")
    payload = models.JSONField()
    payload_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
