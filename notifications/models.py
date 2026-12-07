"""
Central Admin Notification Hub.

A single AdminNotification model that aggregates every public form submission
across EcoIQ so staff can see new leads in one place (with an unread badge in
the admin header) instead of checking each model's changelist.
"""
import logging

from django.db import models
from django.urls import reverse
from django.utils import timezone

logger = logging.getLogger(__name__)


SOURCE_TYPE_CHOICES = [
    ('heating_household', 'Heating — Household Application'),
    ('heating_akimat',    'Heating — Akimat / Partnership'),
    ('heating_company',   'Heating — Company Sponsorship'),
    ('home_assessment',   'Heating — Home Assessment'),
    ('access_request',    'Investor Readiness / Access Request'),
    ('review_request',    'EcoIQ Review Request'),
    ('profile_claim',     'Company Profile Claim'),
    ('newsletter',        'Newsletter Signup'),
    ('contact',           'Contact Form'),
    ('background_task',   'Background Intelligence Task'),
    ('good_agents_opportunity', '114 Good Agents — Opportunity / Discovery Event'),
    ('partner_participation', 'Partner Participation — Organisation Claim / Declaration / Routing Event'),
    ('collaboration_rooms', 'Collaboration Rooms — Room Event / Consent / Promotion'),
    ('other',             'Other'),
]

STATUS_CHOICES = [
    ('unread',   'Unread'),
    ('read',     'Read'),
    ('archived', 'Archived'),
]

SPAM_STATUS_CHOICES = [
    ('unclassified', 'Unclassified'),   # predates screening
    ('accepted',     'Accepted'),       # screened and legitimate
    ('review',       'Needs review'),   # quarantined, team not alerted
    ('rejected',     'Rejected (spam)'),
    ('legitimate',   'Confirmed legitimate'),   # human override
    ('archived',     'Archived'),
]

PRIORITY_CHOICES = [
    ('low',    'Low'),
    ('normal', 'Normal'),
    ('high',   'High'),
    ('urgent', 'Urgent'),
]


class AdminNotification(models.Model):
    title             = models.CharField(max_length=255)
    message           = models.TextField(blank=True, help_text='Short summary of the submission')

    source_type       = models.CharField(max_length=40, choices=SOURCE_TYPE_CHOICES, default='other', db_index=True)
    source_model      = models.CharField(max_length=120, blank=True, help_text='app_label.model of the related object')
    source_object_id  = models.CharField(max_length=64, blank=True)
    admin_url         = models.CharField(max_length=300, blank=True, help_text='Admin change URL of the related object')

    status            = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unread', db_index=True)
    priority          = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='normal', db_index=True)

    contact_name      = models.CharField(max_length=200, blank=True)
    contact_email     = models.EmailField(blank=True)
    phone             = models.CharField(max_length=50, blank=True)
    metadata          = models.JSONField(default=dict, blank=True)

    created_at        = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at           = models.DateTimeField(null=True, blank=True)

    # ── Abuse screening (see notifications/antispam/) ─────────────────────
    # Every field is optional with a safe default so the migration adds them to
    # the existing rows without a rewrite and without reclassifying history:
    # untouched records stay 'unclassified'.
    spam_status       = models.CharField(
        max_length=16, choices=SPAM_STATUS_CHOICES, default='unclassified',
        db_index=True,
        help_text='Screening outcome. "unclassified" means it predates screening.')
    risk_reasons      = models.JSONField(
        default=list, blank=True,
        help_text='Deterministic reason codes; never free text.')
    source_endpoint   = models.CharField(
        max_length=120, blank=True, db_index=True,
        help_text='Which public form produced this (e.g. contact).')
    fingerprint       = models.CharField(
        max_length=64, blank=True, db_index=True,
        help_text='Keyed digest of the normalised submission. Never the message itself.')
    duplicate_count   = models.PositiveIntegerField(
        default=0,
        help_text='Further identical submissions suppressed after the first.')
    classified_at     = models.DateTimeField(null=True, blank=True)
    classified_by     = models.CharField(
        max_length=60, blank=True,
        help_text='Who or what set spam_status — a username, or a command name.')
    previous_status   = models.CharField(
        max_length=16, blank=True,
        help_text='Status before the last bulk classification, so it can be rolled back.')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['spam_status', '-created_at']),
            models.Index(fields=['fingerprint']),
        ]

    @property
    def email_domain(self):
        return self.contact_email.rpartition('@')[2].lower() if '@' in (self.contact_email or '') else ''

    @property
    def is_quarantined(self):
        return self.spam_status in ('review', 'rejected')

    def __str__(self):
        return f'[{self.get_status_display()}] {self.title}'

    def mark_read(self):
        if self.status == 'unread':
            self.status = 'read'
            self.read_at = timezone.now()
            self.save(update_fields=['status', 'read_at'])

    @classmethod
    def unread_count(cls):
        return cls.objects.filter(status='unread').exclude(
            spam_status__in=('review', 'rejected', 'archived')).count()


def create_notification(title, *, source_type='other', message='', instance=None,
                        admin_url='', priority='normal', contact_name='',
                        contact_email='', phone='', metadata=None,
                        spam_status='unclassified', risk_reasons=None,
                        source_endpoint='', fingerprint=''):
    """
    Create an AdminNotification. Never raises — a notification failure must not
    break the user-facing form submission. Returns the object or None.
    """
    try:
        source_model = ''
        source_object_id = ''
        if instance is not None:
            source_model = f'{instance._meta.app_label}.{instance._meta.model_name}'
            source_object_id = str(instance.pk)
            if not admin_url:
                try:
                    admin_url = reverse(
                        f'admin:{instance._meta.app_label}_{instance._meta.model_name}_change',
                        args=[instance.pk],
                    )
                except Exception:
                    admin_url = ''
        return AdminNotification.objects.create(
            title=(title or 'New submission')[:255],
            message=message or '',
            source_type=source_type,
            source_model=source_model,
            source_object_id=source_object_id,
            admin_url=admin_url,
            priority=priority,
            contact_name=(contact_name or '')[:200],
            contact_email=(contact_email or '')[:254],
            phone=(phone or '')[:50],
            metadata=metadata or {},
            spam_status=spam_status or 'unclassified',
            risk_reasons=risk_reasons or [],
            source_endpoint=(source_endpoint or '')[:120],
            fingerprint=(fingerprint or '')[:64],
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception('create_notification failed: %s', exc)
        return None
