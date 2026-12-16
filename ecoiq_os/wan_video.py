"""Operator-only Alibaba Model Studio adapter for fixed generic Living Mizan B-roll.

No network calls on import, no credentials passed to the browser, no automatic
retry of a potentially billable POST. WAN 2.2 command is an offline handoff.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import URLError

from ecoiq_os.living_mizan_video import broll_prompt, cloud_payload

WORKSPACE = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9-]{0,127}')
TASK = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9-]{0,127}')
REGIONS = frozenset({'ap-southeast-1', 'cn-beijing', 'us-east-1', 'ap-northeast-1',
                     'eu-central-1', 'cn-hongkong'})
MAX_RESPONSE = 262144
STATUSES = frozenset({'PENDING', 'RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELED', 'UNKNOWN'})


class WanError(RuntimeError):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class WanClient:
    def __init__(self, workspace: str, region: str, api_key: str, *, opener=None):
        if not isinstance(workspace, str) or not WORKSPACE.fullmatch(workspace) or region not in REGIONS:
            raise ValueError('Configure a supported Model Studio workspace and region.')
        if not isinstance(api_key, str) or not 1 <= len(api_key) <= 512 or any(ord(c) < 33 or ord(c) > 126 for c in api_key):
            raise ValueError('Configure a valid server-side API key.')
        self.base = f'https://{workspace}.{region}.maas.aliyuncs.com/api/v1'
        self._key = api_key
        self._opener = opener if opener is not None else build_opener(_NoRedirect())

    def _call(self, method, path, payload=None):
        headers = {'Authorization': f'Bearer {self._key}', 'Accept': 'application/json'}
        data = None
        if payload is not None:
            headers.update({'Content-Type': 'application/json', 'X-DashScope-Async': 'enable'})
            data = json.dumps(payload).encode('utf-8')
        req = Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with self._opener.open(req, timeout=30) as response:
                raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise WanError('Provider response exceeds size limit.')
            raw_json = json.loads(raw)
            output = raw_json.get('output') if isinstance(raw_json, dict) else None
            if not isinstance(output, dict):
                raise WanError('Provider did not return a task; verify account/model availability.')
            task_id, status = output.get('task_id'), output.get('task_status')
            if not isinstance(task_id, str) or not TASK.fullmatch(task_id) or status not in STATUSES:
                raise WanError('Invalid task response from video provider.')
            result = {'task_id': task_id, 'status': status, 'provider': 'Alibaba Model Studio'}
            if status == 'SUCCEEDED':
                url = output.get('video_url')
                if not isinstance(url, str) or len(url) > 4096:
                    raise WanError('Successful video task is missing a valid output URL.')
                parsed = urlsplit(url)
                if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
                    raise WanError('Unsafe video output URL returned by provider.')
                result['video_url'] = url  # operator only; not fetched server-side
            return result
        except (URLError, OSError, ValueError, TypeError, RecursionError):
            # Do not expose provider headers, response body, URL query or key.
            raise WanError('Video request failed; check provider status before any paid retry.') from None

    def submit(self, domain_code: str, model: str = 'wan3.0-video', *, confirm_paid: bool = False):
        if confirm_paid is not True:
            raise WanError('Explicit operator confirmation of billable generation is required.')
        return self._call('POST', '/services/aigc/video-generation/video-synthesis', cloud_payload(domain_code, model))

    def poll(self, task_id: str):
        if not isinstance(task_id, str) or not TASK.fullmatch(task_id):
            raise ValueError('Invalid provider task identifier.')
        result = self._call('GET', '/tasks/' + task_id)
        if result['task_id'] != task_id:
            raise WanError('Provider returned an unrelated task.')
        return result


def wan22_command(domain_code: str, checkpoint_dir: str = './Wan2.2-TI2V-5B') -> list[str]:
    """Print the official local CUDA inference command; never run it implicitly."""
    if not isinstance(checkpoint_dir, str) or not checkpoint_dir.strip() or checkpoint_dir.startswith('-'):
        raise ValueError('Checkpoint directory required.')
    return ['python', 'generate.py', '--task', 'ti2v-5B', '--size', '1280*704', '--ckpt_dir', checkpoint_dir,
            '--offload_model', 'True', '--convert_model_dtype', '--t5_cpu', '--prompt', broll_prompt(domain_code)]
