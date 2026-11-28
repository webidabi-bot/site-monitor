"""Standalone manual HTTP checks. No scheduler, Git operations, or system services."""
import concurrent.futures
import datetime as dt
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request

MAX_SITES = 50
MAX_BYTES = 256 * 1024


def timestamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def validate_config(doc):
    if not isinstance(doc, dict) or set(doc) - {'sites', 'timeoutSeconds', 'slowMs'}:
        raise ValueError('Use an object with sites, timeoutSeconds, and slowMs only.')
    timeout, slow = doc.get('timeoutSeconds', 5), doc.get('slowMs', 800)
    for value, low, high, name in [(timeout, .1, 15, 'timeoutSeconds'), (slow, 1, 15000, 'slowMs')]:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f'{name} must be a number from {low} to {high}.')
    sites = doc.get('sites')
    if not isinstance(sites, list) or not 1 <= len(sites) <= MAX_SITES:
        raise ValueError(f'sites must contain 1 to {MAX_SITES} entries.')
    seen, normalized = set(), []
    for i, site in enumerate(sites, 1):
        if not isinstance(site, dict) or set(site) != {'id', 'name', 'url'}:
            raise ValueError(f'Site {i} needs exactly id, name, and url.')
        sid, name, url = site['id'], site['name'], site['url']
        if not isinstance(sid, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}', sid) or sid in seen:
            raise ValueError(f'Site {i} needs a unique lowercase slug id.')
        if not isinstance(name, str) or not name.strip() or len(name) > 200:
            raise ValueError(f'Site {i} name must be nonempty text up to 200 characters.')
        if not isinstance(url, str) or len(url) > 2048 or any(c.isspace() or ord(c) < 32 for c in url):
            raise ValueError(f'Site {i} URL is invalid.')
        try:
            parsed = urllib.parse.urlsplit(url)
            port = parsed.port
            valid = parsed.scheme in ('http', 'https') and parsed.hostname and not parsed.username and not parsed.password and not parsed.fragment and (port is None or port > 0)
        except ValueError:
            valid = False
        if not valid:
            raise ValueError(f'Site {i} needs an HTTP(S) URL without credentials or a fragment.')
        seen.add(sid)
        normalized.append({'id': sid, 'name': name, 'url': url})
    return {'sites': normalized, 'timeoutSeconds': timeout, 'slowMs': slow}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def classify(http, ms, slow_ms):
    if http is None or http >= 400 or http < 200:
        return 'down'
    if 300 <= http < 400:
        return 'redirect'
    return 'slow' if ms > slow_ms else 'up'


def probe(site, timeout, slow_ms):
    started = time.monotonic()
    result = {**site, 'status': 'down', 'http': None, 'ms': None, 'checkedAt': timestamp(), 'redirectTo': None, 'error': None}
    # No cookies, credentials, ambient proxies, redirects, or response body storage.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(site['url'], headers={'User-Agent': 'Site-Monitor/0.1'})
    try:
        try:
            response = opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            result['http'] = response.code
            result['ms'] = round((time.monotonic() - started) * 1000)
            result['status'] = classify(response.code, result['ms'], slow_ms)
            if result['status'] == 'redirect':
                result['redirectTo'] = response.headers.get('Location')
    except (OSError, ValueError, urllib.error.URLError) as error:
        result['error'] = str(getattr(error, 'reason', error))[:400]
    return result


def run_checks(config):
    config = validate_config(config)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda s: probe(s, config['timeoutSeconds'], config['slowMs']), config['sites']))
    return {'schema': 1, 'checkedAt': timestamp(), 'timeoutSeconds': config['timeoutSeconds'], 'slowMs': config['slowMs'], 'sites': results}


def parse_json(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError('JSON files must be 256 KiB or smaller.')
    try:
        return json.loads(raw, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite numbers are not valid JSON.')))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError('Invalid JSON. Check the file syntax.') from error
