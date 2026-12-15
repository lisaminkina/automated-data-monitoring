"""Normalize synthetic public-ATS feed snapshots without accessing live accounts.

Adapted from the production project's structured-feed, deduplication and
validation concepts. This demo makes no network requests.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

GENERAL = re.compile(r"open[- ]application|general[- ]application|talent[- ]pool|talent[- ]network|spontaneous[- ]application", re.I)
TRACKING = {"gclid", "fbclid", "ref", "source"}
MAX_BYTES = 2_000_000


@dataclass(frozen=True)
class Posting:
    company: str
    title: str
    url: str
    location: str
    provider: str
    status: str = "LISTED_NOT_LIVE_VERIFIED"


def canonical(value: str) -> str:
    """Remove tracking parameters but preserve identifiers and other semantics."""
    try:
        u = urlsplit(str(value or '').strip())
        if u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password:
            return ''
        query = urlencode(sorted((k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
                                 if not k.lower().startswith('utm_') and k.lower() not in TRACKING))
        return urlunsplit((u.scheme.lower(), u.netloc.lower(), u.path.rstrip('/') or '/', query, ''))
    except ValueError:
        return ''


def _rows(value):
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError('Expected a list of job objects')
    return value


def parse_feed(provider: str, raw: str, company: str) -> tuple[list[Posting], int]:
    """Map four real provider schemas to one internal model; reject invalid rows."""
    if provider == 'teamtailor':
        root = ET.fromstring(raw)
        if root.tag != 'rss' or root.find('channel') is None:
            raise ValueError('Not a recognised RSS feed')
        rows = [(x.findtext('title'), x.findtext('link'), x.findtext('location'))
                for x in root.findall('./channel/item')]
    else:
        payload = json.loads(raw)
        if provider == 'greenhouse':
            rows = [(x.get('title'), x.get('absolute_url'), (x.get('location') or {}).get('name'))
                    for x in _rows(payload['jobs'])]
        elif provider == 'lever':
            rows = [(x.get('text'), x.get('hostedUrl'), (x.get('categories') or {}).get('location'))
                    for x in _rows(payload)]
        elif provider == 'ashby':
            rows = [(x.get('title'), x.get('jobUrl') or x.get('applyUrl'), x.get('location'))
                    for x in _rows(payload['jobs']) if x.get('isListed') is not False]
        else:
            raise ValueError('Unsupported provider')
    output, rejected = [], 0
    for title, url, location in rows:
        title = str(title or '').strip()
        url = canonical(url)
        if not title or not url or GENERAL.search(title):
            rejected += 1
            continue
        output.append(Posting(company, title, url, str(location or '').strip(), provider))
    return output, rejected


def run(manifest: Path, output: Path, now: datetime | None = None) -> dict:
    """Process a manifest; retain per-source evidence and distinguish errors from empty feeds."""
    now = now or datetime.now(timezone.utc)
    sources = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(sources, list) or not sources:
        raise ValueError('Manifest must contain at least one source')
    records, log = {}, []
    duplicates, rejected = 0, 0
    for source in sources:
        company, provider = source['company'], source['provider']
        try:
            base = manifest.parent.resolve()
            path = (base / source['file']).resolve()
            if not path.is_relative_to(base):
                raise ValueError('Feed must be inside the fixture directory')
            if path.stat().st_size > MAX_BYTES:
                raise ValueError('Feed exceeds size limit')
            batch, invalid = parse_feed(provider, path.read_text(encoding='utf-8'), company)
            rejected += invalid
            for posting in batch:
                key = (posting.company.casefold(), posting.url)
                if key in records:
                    duplicates += 1
                else:
                    records[key] = posting
            status = 'LIST_READ' if batch else ('NO_SPECIFIC_POSTINGS' if invalid else 'EMPTY_FEED')
            log.append({'company': company, 'provider': provider, 'status': status,
                        'valid_records': len(batch), 'rejected_records': invalid, 'detail': ''})
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as exc:
            log.append({'company': company, 'provider': provider, 'status': 'FETCH_OR_PARSE_ERROR',
                        'valid_records': 0, 'rejected_records': 0, 'detail': type(exc).__name__})
    output.mkdir(parents=True, exist_ok=True)
    fields = list(Posting.__dataclass_fields__)
    with (output / 'postings.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(asdict(x) for x in records.values())
    with (output / 'source_log.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(log[0]))
        writer.writeheader()
        writer.writerows(log)
    summary = {'timestamp_utc': now.isoformat(), 'mode': 'synthetic_offline_demo',
               'sources_attempted': len(log), 'unique_postings': len(records),
               'duplicates_removed': duplicates, 'invalid_or_general_records': rejected,
               'source_statuses': dict(Counter(x['status'] for x in log)),
               'live_apply_verified': 0}
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=Path('examples/sources.json'))
    parser.add_argument('--output', type=Path, default=Path('output'))
    args = parser.parse_args()
    print(json.dumps(run(args.manifest, args.output), indent=2))


if __name__ == '__main__':
    main()
