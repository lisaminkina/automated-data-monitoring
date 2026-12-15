import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from src.monitor import canonical, parse_feed, run
from src.health import scan_is_fresh


@pytest.mark.parametrize('url,expected', [
    ('https://X.example/a/?utm_source=x#apply', 'https://x.example/a'),
    ('https://x.example/job?id=1&utm_medium=x', 'https://x.example/job?id=1'),
    ('https://x.example/job?id=2', 'https://x.example/job?id=2'),
    ('javascript:alert(1)', ''),
    ('https://name:password@x.example/job', ''),
])
def test_canonical(url, expected):
    assert canonical(url) == expected


@pytest.mark.parametrize('provider,raw', [('greenhouse', '{}'), ('lever', '{}'), ('ashby', '{"jobs":{}}'), ('teamtailor', '<html/>')])
def test_malformed_not_empty(provider, raw):
    with pytest.raises((ValueError, KeyError)):
        parse_feed(provider, raw, 'Example')


def test_demo_pipeline(tmp_path):
    manifest = Path(__file__).resolve().parents[1] / 'examples/sources.json'
    summary = run(manifest, tmp_path)
    assert summary['sources_attempted'] == 6
    assert summary['unique_postings'] == 5
    assert summary['duplicates_removed'] == 1
    assert summary['invalid_or_general_records'] == 2
    assert summary['live_apply_verified'] == 0
    assert summary['source_statuses'] == {'LIST_READ': 4, 'EMPTY_FEED': 1, 'FETCH_OR_PARSE_ERROR': 1}
    with (tmp_path / 'postings.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 5
    assert all(r['status'] == 'LISTED_NOT_LIVE_VERIFIED' for r in rows)
    assert len({(r['company'], r['url']) for r in rows}) == 5
    assert json.loads((tmp_path / 'summary.json').read_text()) == summary


@pytest.mark.parametrize('timestamp,expected', [
    ('2026-01-10T23:40:00+00:00', True),
    ('2026-01-10T08:50:00+00:00', True),
    ('2026-01-10T08:49:59+00:00', False),
    ('2026-01-11T08:50:01+00:00', False),
    ('2026-01-11T08:00:00', False),
    ('invalid', False),
    ('', False),
])
def test_freshness(timestamp, expected):
    now = datetime(2026, 1, 11, 8, 50, tzinfo=timezone.utc)
    assert scan_is_fresh(timestamp, now) is expected
