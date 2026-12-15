# Technical notes

## Data contracts

The manifest is a JSON list of fictional sources with company, provider and relative fixture filename. The provider schemas use the Greenhouse `jobs` array, Lever array, Ashby `jobs` array, and a minimal RSS channel. The RSS fixture intentionally simplifies location metadata. Records normalise to company, title, canonical URL, location, provider and evidence status.

## Quality and failure semantics

Deduplication is by case-insensitive company plus canonical URL. Known tracking parameters are removed, while other query parameters are retained to avoid merging distinct IDs. A general application or missing title/URL is not a specific posting. A recognised feed returning zero items is distinguished from a failed read or parse. Every attempted source produces a log row. The demo does not perform live Apply checks and does not infer geography, salary or eligibility from labels.

## Operational health

The health function evaluates elapsed time in UTC with a 24-hour default threshold. It rejects missing, naive, malformed and future timestamps. Tests include a previous-calendar-day scan that remains fresh. The production daily report also checks source coverage and downstream completeness; those live checks are outside this offline demo.

## Integration boundary

The operational system writes to controlled Google Sheets tabs through a service account configured in GitHub Secrets. The demo intentionally replaces that adapter with CSV/JSON; no Google credentials are necessary. A future adapter should use a new dedicated test spreadsheet, minimal permissions and a schema-checked write path. The example environment file documents placeholders only.
