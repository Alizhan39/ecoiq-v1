"""Explicit, bounded staff CLI for evaluating existing approved model routes."""
import json
from time import perf_counter

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from ai_gateway.exceptions import AIGatewayError
from ai_gateway.registry import registry
from ai_gateway.service import service
from ecoiq_os.civilization_demo import run_demo
from ecoiq_os.hikmah_benchmark import evaluate_trial, failed_trial, plan, summarize
from ecoiq_os.hikmah_lab import build_prompt


class Command(BaseCommand):
    help = "Dry-run or explicitly execute a bounded free-only Hikmah schema benchmark."

    def add_arguments(self, parser):
        parser.add_argument("--model-key", action="append", default=[])
        parser.add_argument("--trials", type=int, default=1)
        parser.add_argument("--staff-id", type=int)
        parser.add_argument("--execute", action="store_true")

    def handle(self, *args, **options):
        keys = options["model_key"]
        report = run_demo()
        try:
            result = plan(report, keys, options["trials"])
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        if options["execute"]:
            if not keys or not options["staff_id"]:
                raise CommandError("Execution requires explicit model keys and an active staff ID.")
            if (not getattr(settings, "AI_FREE_ONLY", False)
                    or getattr(settings, "AI_ALLOW_PAID_MODELS", True)
                    or not getattr(settings, "AI_STAFF_MODEL_OVERRIDE_ENABLED", False)):
                raise CommandError("Free-only policy and staff model pinning must be enabled.")
            user = get_user_model().objects.filter(
                pk=options["staff_id"], is_active=True, is_staff=True).first()
            if user is None:
                raise CommandError("Active staff account required.")
            try:
                for key in keys:
                    registry.resolve(key, user)
            except AIGatewayError as exc:
                raise CommandError("A requested model is not approved or configured.") from exc
            result["registry_checked"] = True
            result["live_execution_requested"] = True
            for key in keys:
                for index in range(options["trials"]):
                    start = perf_counter()
                    try:
                        response = service.chat(user=user, message=build_prompt(report), model_key=key,
                                                language="en", context={"module": "civilization_hikmah"},
                                                mode="deep")
                    except AIGatewayError as exc:
                        row = failed_trial(key, exc.code, round((perf_counter() - start) * 1000))
                    else:
                        row = evaluate_trial(report, key, response, round((perf_counter() - start) * 1000))
                    row["trial"] = index + 1
                    result["results"].append(row)
        result["summaries"] = summarize(keys, result["results"])
        self.stdout.write(json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2))
