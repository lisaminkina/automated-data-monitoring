# Automated Data Monitoring

An AI-assisted workflow automation case study: turning fragmented job-market feeds into structured, auditable data. The public demonstration uses synthetic fixtures and runs entirely offline, without credentials or access to personal information.

## Business problem

Manual monitoring of multiple career platforms is repetitive and difficult to audit. Different providers use different schemas; duplicate records, incomplete responses and stale listings can lead to incorrect decisions. The project was designed to centralise collection, validate data, maintain an audit trail and distinguish technical failures from genuine empty results.

## Production system vs. portfolio demo

The private operational system uses Python, public ATS endpoints, Google Sheets API, Google Apps Script and GitHub Actions. Its recorded registry contained 367 sources on 15 December 2026. A recorded scan attempted all 367 sources; that does **not** mean all yielded complete listings. The public repository is a deliberately smaller, independently runnable reconstruction of selected pipeline components, not the live system or its commit history.

| Capability | Operational system | Public demo |
|---|---|---|
| Provider integration | Public ATS feeds and HTML fallbacks | Four provider-format synthetic fixtures |
| Normalisation / validation | Yes | Yes |
| Deduplication | Yes | Yes |
| Storage | Google Sheets | Local CSV and JSON |
| Health checks | Daily status and scheduled workflows | Freshness function and regression tests |
| Application verification | Separate review stage | Not performed |
| Credentials | Private configuration | None required |

## Architecture

```mermaid
flowchart LR
    A[Provider-format fixtures] --> B[Schema-specific parsers]
    B --> C[Validate and normalise]
    C --> D[Deduplicate]
    D --> E[CSV and JSON reports]
    B --> F[Source audit log]
    G[GitHub Actions] --> H[Automated tests and demo execution]
```

The operational architecture additionally uses Google Sheets as the storage layer and scheduled source collection; those integrations are intentionally not connected in this demo.

## Run locally

Python 3.11 or newer. From the repository root:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.monitor --output output
```

The demo command uses only the Python standard library. `pytest` is needed for the test suite. No network request or real job application is made.

## Demonstration results

The synthetic dataset contains six sources: four readable non-empty feeds, one valid empty feed, and one intentionally missing file simulating a failed acquisition. The pipeline produces five unique postings, removes one duplicate and rejects two invalid or general application records. An explicitly unlisted Ashby item is excluded upstream. All output postings are marked `LISTED_NOT_LIVE_VERIFIED`. The example does not prove that any real job is currently open.

Outputs: `output/postings.csv`, `output/source_log.csv`, and `output/summary.json`. The error record remains visible, rather than being misrepresented as a source with no jobs. Re-running the same fixture set recreates the snapshot without accumulating duplicates.

## Project ownership and AI assistance

This case study demonstrates business-process definition, selection of data sources, validation rules, exception handling, operational monitoring and iterative improvements. Development was AI-assisted, including code generation, debugging and documentation. It is not presented as evidence that all Python code was written independently. The public demo was reconstructed with AI assistance from the private project's documented architecture and selected implementation patterns.

## Limits and safety

- Synthetic data only; no personal application history, employer shortlist or live spreadsheet identifier.
- No scraping, authentication, CAPTCHA bypass or automatic applications in this demonstration.
- A valid feed entry is not equivalent to a verified open application form.
- The demo is a point-in-time snapshot, not a persistent historical database or a production service.
- No public licence is granted by this draft; decide on a licence before inviting external reuse.

See [technical notes](docs/DESIGN.md) for data contracts and testing decisions.
