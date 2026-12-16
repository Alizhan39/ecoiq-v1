"""Optional browser fixture test of the real staff UI; Django API is mocked.

Run from repo root with Python Playwright and Chromium installed. This does not
replace full Django integration, production environment or Remotion testing.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

from ecoiq_os.living_mizan import analyse, catalogue
from ecoiq_os.living_mizan_video import build_video_plan

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / 'templates/video_studio.html').read_text()
STYLE = re.search(r'<style>(.*?)</style>', TEMPLATE, re.S).group(1)
FRAGMENT = re.search(r'<section class="vs-workflow lm-studio".*?</section>', TEMPLATE, re.S).group(0)
FRAGMENT = FRAGMENT.replace("{% url 'api_v2:living_mizan' %}", '/api/v2/living-mizan/').replace(
    '{% csrf_token %}', '<input type="hidden" name="csrfmiddlewaretoken" value="test-only">')
HTML = f'<html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}</style></head><body><div class="vs-wrap">{FRAGMENT}</div><script src="/studio.js"></script></body></html>'
JS = (ROOT / 'static/js/living-mizan-studio.js').read_text()


def api(route):
    if route.request.method == 'GET':
        route.fulfill(json=catalogue())
        return
    data = route.request.post_data_json
    formula = data.pop('video_formula')
    result = analyse(**data)
    result['video_plan'] = build_video_plan(result, formula)
    for lead in result['quran_reference_leads']:
        lead['passages'] = []
        lead['passages_truncated'] = False
    route.fulfill(json=result)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'))
        page = browser.new_page(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.route('https://ecoiq.test/', lambda route: route.fulfill(content_type='text/html', body=HTML))
        page.route('https://ecoiq.test/studio.js', lambda route: route.fulfill(content_type='application/javascript', body=JS))
        page.route('https://ecoiq.test/api/v2/living-mizan/', api)
        page.goto('https://ecoiq.test/')
        page.locator('#lm-run').click()
        page.locator('#lm-result').wait_for(state='visible')
        assert page.locator('#lm-baseline').inner_text() == '60.0 %'
        assert page.locator('#lm-alternative').inner_text() == '90.0 %'
        assert '16:90' in page.locator('#lm-verses').inner_text()
        assert 'No reviewed source passage available' in page.locator('#lm-verses').inner_text()
        assert page.locator('#lm-scenes li').count() == 4
        with page.expect_download() as downloaded:
            page.locator('#lm-export').click()
        props = json.loads(Path(downloaded.value.path()).read_text())
        assert props['mode'] == 'ILLUSTRATIVE SYNTHETIC SCENARIO'
        assert props['baseline'] == '60.0'
        for width in (1280, 768, 375):
            page.set_viewport_size({'width': width, 'height': 900})
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), width
        page.locator('#lm-mode').select_option('reported')
        assert page.locator('#lm-result').is_hidden()
        page.locator('#lm-period').fill('2026-04')
        page.locator('#lm-source').fill('reported:sample')
        page.locator('#lm-alt-source').fill('scenario:sample')
        page.locator('#lm-baseline-eligible_workers_at_or_above_local_benchmark').fill('60')
        page.locator('#lm-baseline-assessed_workers').fill('100')
        page.locator('#lm-alternative-eligible_workers_at_or_above_local_benchmark').fill('75')
        page.locator('#lm-alternative-assessed_workers').fill('100')
        page.locator('#lm-run').click()
        page.locator('#lm-result').wait_for(state='visible')
        assert '75.00' in page.locator('#lm-alternative').inner_text()
        assert 'NOT VERIFIED' in page.locator('#lm-mode-result').inner_text()
        assert not errors, errors
        browser.close()
        print('Living Mizan studio fixture: desktop/tablet/mobile, calculation, context, storyboard and JSON download passed.')


if __name__ == '__main__':
    main()
