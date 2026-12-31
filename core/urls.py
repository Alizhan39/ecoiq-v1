from django.urls import path
from django.views.generic import RedirectView
from . import views
from . import globe as globe_views
from . import why_views
from harvester import views as harvester_views
from . import spa
from . import process_workspace
from . import ai_review
from . import formula_studio
from api.v2_civilization import civilization_studio

urlpatterns = [
    # Private research Studio; the API retains the identical staff gate.
    path('civilization-studio/', civilization_studio, name='civilization_studio'),
    path('business-os/formulas/<slug:project_slug>/', formula_studio.formula_studio, name='formula_studio'),
    path('business-os/formulas/<slug:project_slug>/flow/', formula_studio.formula_flow_shell,
         name='formula_flow_shell'),
    path('business-os/ai-review/', ai_review.review_queue, name='ai_review_queue'),
    path('business-os/ai-review/<slug:project_slug>/<int:review_id>/',
         ai_review.review_detail, name='ai_review_detail'),
    # Authenticated Business OS pilot UI. API retains all project permissions.
    path('business-os/processes/', process_workspace.process_workspace, name='process_workspace'),
    path('labs/interactive/', spa.spa_view, name='interactive_lab'),
    # Landing page — public homepage
    # ── React SPA ─────────────────────────────────────────────────────────
    #
    # These routes keep their PATH and their URL NAME and change only their
    # view, so `{% url 'home' %}` and friends still resolve from the ~100
    # pages that are still server-rendered, and nothing about ordering or
    # prefix behaviour changes. The Django views and templates they used to
    # render are removed in the follow-up commit, AFTER the React routing has
    # been verified in production — see docs/product/FRONTEND_DEPLOYMENT.md.
    path('',                                        spa.spa_view,            name='home'),

    # /rankings/ → canonical company rankings (alias for /companies/)
    path('rankings/', RedirectView.as_view(url='/companies/', permanent=False), name='rankings'),
    # UK Infrastructure & Utilities Intelligence ranking (read-only)
    path('rankings/utilities/', harvester_views.utilities_ranking, name='utilities_ranking'),

    # Living Infrastructure Earth — read-only globe data (Phase 0 + 2)
    path('api/globe/layers/', globe_views.globe_layers, name='globe_layers'),
    path('api/globe/country/<slug:slug>/', globe_views.globe_country, name='globe_country'),
    # Global Intelligence Command Globe (Phase 2)
    path('api/globe/heatmap/', globe_views.globe_heatmap, name='globe_heatmap'),
    path('api/globe/compare/', globe_views.globe_compare, name='globe_compare'),
    path('api/globe/signals/', globe_views.globe_signals, name='globe_signals'),
    path('api/globe/agent-activity/', globe_views.globe_agent_activity, name='globe_agent_activity'),

    # WHY Engine — explainability (Boardroom Mode + Decision Defense Pack + API)
    path('why/country/<slug:slug>/', why_views.why_country_page, name='why_country'),
    path('why/company/<slug:slug>/', why_views.why_company_page, name='why_company'),
    path('why/country/<slug:slug>/pack.pdf', why_views.defense_pack_country, name='why_country_pack'),
    path('why/company/<slug:slug>/pack.pdf', why_views.defense_pack_company, name='why_company_pack'),
    path('api/why/country/<slug:slug>/', why_views.api_why_country, name='api_why_country'),
    path('api/why/company/<slug:slug>/', why_views.api_why_company, name='api_why_company'),

    # ESG Assessment app
    path('esg/',                                    views.index,             name='index'),
    path('esg/upload/',                             views.upload,            name='upload'),
    path('esg/assessment/<int:pk>/',                views.assessment_detail, name='assessment_detail'),
    path('esg/assessment/<int:pk>/questionnaire/',  views.questionnaire,     name='questionnaire'),
    path('esg/assessment/<int:pk>/run-analysis/',   views.run_analysis,      name='run_analysis'),
    path('esg/assessment/<int:pk>/report/',         views.report,            name='report'),
    path('esg/assessment/<int:pk>/report/pdf/',     views.report_pdf,        name='report_pdf'),

    # Public share link — no auth required
    path('share/<uuid:token>/',                      views.share_report,      name='share_report'),

    # EcoIQ Methodology — public Ethical Intelligence Framework page

    # EcoIQ About — founder story, mission, framework
    path('about/',                                   spa.spa_view,             name='about'),

    # EcoIQ Intelligence — public. A deliberate placeholder until the full
    # experience ships; the primary navigation needs a destination and the path
    # was freed by moving the staff-only Environmental Intelligence OS to
    # /intelligence-os/. Claims no capability and shows no figures.
    path('intelligence/',                            spa.spa_view,             name='intelligence'),

    # EcoIQ Pricing — plan comparison, billing toggle, FAQ
    path('pricing/',                                 spa.spa_view,             name='pricing'),

    # EcoIQ API Documentation — v1 endpoints, auth, rate limits, SDK quick-start
    path('api-docs/',                                views.api_docs,           name='api_docs'),

    # EcoIQ Register — new account creation
    path('register/',                                views.register,           name='register'),

    # EcoIQ Dashboard — authenticated user home
    path('dashboard/',                               views.dashboard,          name='dashboard'),

    # /claim/ → canonical claim-profile shortcut (leads app handles the form)
    path('claim/', RedirectView.as_view(url='/request-access/claim/', permanent=False), name='claim'),

    # EcoIQ Platform — five intelligence modules overview

    # EcoIQ Ethical Governance Intelligence Framework
    path('ethical-governance/',    views.ethical_governance,    name='ethical_governance'),

    # EcoIQ Capital Ethics Compendium — 114 governance principles
    path('governance-principles/', views.governance_principles,  name='governance_principles'),

    # EcoIQ Investors — pre-seed opportunity page
    path('investors/',          views.investors,          name='investors'),

    # EcoIQ Press — press kit, key facts, boilerplate, media contact
    path('press/',              views.press,              name='press'),

    # EcoIQ Newsletter — popup signup endpoint (JSON/AJAX, POST only)
    path('newsletter/signup/',  views.newsletter_signup,  name='newsletter_signup'),

    # EcoIQ Value Distribution — stakeholder value map + Rizq model

    # EcoIQ Visual Intelligence — Khalifa Impact + Kazakhstan transition map

    # EcoIQ Sample Investor Readiness Report — public demo report

    # EcoIQ Stewardship — climate intelligence + real-world stewardship

    # Tazkiyah 114 — PUBLIC concept/marketing landing page (no draft content).
    # Detailed Surah/reflection content stays in the staff-only previews
    # (tazkiyah_preview, …_struggles_preview, …_daily_preview, …_repair_engine_preview).
    path('tazkiyah-114/', views.tazkiyah_landing, name='tazkiyah'),
    path('surah-map/',    views.tazkiyah_landing, name='surah_map'),   # public alias

    # EcoIQ Global Intelligence — interactive country coverage map

    # EcoIQ Khalifa Tours Impact Story — flagship visual narrative

    # Khalifa Stewardship Tours — premium institutional landing page
    path('khalifa-tours/', views.khalifa_stewardship_tours, name='khalifa_stewardship_tours'),

    # EcoIQ Kazakhstan Transition Brief — flagship visual intelligence page

    # EcoIQ Visual Lab — staff-only verification page for Visual Intelligence islands
    path('visual-lab/', views.visual_lab, name='visual_lab'),

    # Tazkiyah 114 — STAFF-ONLY internal preview of the surah seed dataset (not public)
    path('tazkiyah-114-preview/', views.tazkiyah_preview, name='tazkiyah_preview'),

    # Tazkiyah 114 — STAFF-ONLY "Choose Your Struggle" journey preview (not public)
    path('tazkiyah-114-struggles-preview/', views.tazkiyah_struggles_preview, name='tazkiyah_struggles_preview'),

    # Tazkiyah 114 — STAFF-ONLY Daily Tazkiyah tracker preview (static/demo, not public)
    path('tazkiyah-114-daily-preview/', views.tazkiyah_daily_preview, name='tazkiyah_daily_preview'),

    # Tazkiyah 114 — STAFF-ONLY Qur'an Repair Engine architecture preview (read-only, not public)
    path('tazkiyah-114-repair-engine-preview/', views.tazkiyah_repair_engine_preview, name='tazkiyah_repair_engine_preview'),

    # Tazkiyah 114 — STAFF-ONLY internal dashboard linking all preview tools (not public)
    path('tazkiyah-114-dashboard/', views.tazkiyah_dashboard, name='tazkiyah_dashboard'),

    # EcoIQ Video Studio — staff-only video workflow (rendering is offline/build-time)
    path('video-studio/', views.video_studio, name='video_studio'),

    # Hikma Company Intelligence — Evidence Layer terminal (read-only, API-driven)
    path('company-intelligence/<slug:slug>/', views.company_intelligence, name='company_intelligence'),

    # EcoIQ Contact — React, posting to /api/v2/contact/.
    #
    # /contact/submit/ is gone with the server-rendered form. It was the only
    # thing that posted to it, and leaving a second public write endpoint into
    # the same notification table would be a second door into the same room —
    # which is exactly how the June-August abuse incident got in. The abuse
    # screening moved with it: see api/v2_contact.py and
    # notifications/tests_antispam.py.
    path('contact/',        spa.spa_view,         name='contact'),

    # ── Permanent redirects to the React app ─────────────────────────────
    #
    # These paths kept their URL NAMES, so `{% url 'methodology' %}` in the
    # templates that are still server-rendered continues to resolve — it now
    # resolves to a 301. See core/redirects.py for why each destination is the
    # one it is.
    *[
        path(old.strip('/') + '/', RedirectView.as_view(url=new, permanent=True),
             name=name)
        for old, new, name in (
            ('/methodology/', '/trust/', 'methodology'),
            ('/platform/', '/labs/', 'platform'),
            ('/value-distribution/', '/about/', 'value_distribution'),
            ('/stewardship/', '/intelligence/', 'stewardship'),
            ('/global-intelligence/', '/intelligence/', 'global_intelligence'),
            ('/kazakhstan-map/', '/intelligence/', 'kazakhstan_map'),
            ('/kazakhstan-transition-brief/', '/intelligence/', 'kazakhstan_transition_brief'),
            ('/khalifa-impact/', '/intelligence/', 'khalifa_impact'),
            ('/sample-report/', '/intelligence/', 'sample_report'),
            ('/khalifa-tours-impact/', '/tours/', 'khalifa_tours_impact'),
        )
    ],

    # SEO — robots.txt served as plain text from templates/robots.txt
    path('robots.txt', views.robots_txt, name='robots_txt'),
]
