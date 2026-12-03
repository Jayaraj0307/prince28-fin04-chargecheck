# \# ChargeCheck - Database Verification

#

# \## D03 - Database Verification

#

# \## PostgreSQL Index VerificationDocuments table

* ix\_documents\_doc\_type - B-tree index on doc\_type
* ix\_documents\_metadata\_gin - GIN index on JSONB metadata
* ix\_documents\_sha256 - B-tree index on sha256
* pk\_documents - Primary key on id
* uq\_documents\_external\_id - Unique index on external\_id

### Pages table

* ix\_pages\_document\_id - B-tree index on document\_id
* pk\_pages - Primary key on id

## EXPLAIN Query Plan

Query:
EXPLAIN SELECT \* FROM documents WHERE doc\_type = 'record';

Verified output:
Index Scan using ix\_documents\_doc\_type on documents
Index Cond: ((doc\_type)::text = 'record'::text)

Result: PostgreSQL uses ix\_documents\_doc\_type to filter documents by doc\_type.

## Verification Environment

* Database: PostgreSQL
* Database service: Docker Compose
* Index definitions: Verified using pg\_indexes
* Query plan: Verified using EXPLAIN





\## D05 - CI/CD and Production Verification



\### CI/CD Pipeline

\- GitHub Actions runs linting, formatting, database migrations, and tests.

\- The Docker image is built and pushed to GitHub Container Registry.

\- Successful pushes to main trigger production deployment to Render.

\- The CD workflow verifies production health after CI succeeds.



\### Smoke Test

\- Script: `scripts/smoke.py`

\- Endpoint: `/health`

\- Expected HTTP status: 200

\- Expected response status: `ok`

\- Local smoke test passed against the live production API.



\### Rollback Drill

1\. Identify the last known-good production deployment in Render.

2\. Use Render's rollback option to restore that deployment if a release fails.

3\. Run `uv run python scripts/smoke.py`.

4\. Confirm the health endpoint returns HTTP 200.

5\. Record the rollback result and recovery time.



\### Deployment Lead Time

Measure lead time from merging a commit into `main` until the production smoke test passes. Record the actual duration using GitHub Actions and Render deployment timestamps. Do not estimate or invent a duration.

## D06 - Corpus Downloader and Dataset

### Sources and Corpus
- Source URLs: 10 across 8 named banks.
- Original corpus restored: 10 files.
- Valid PDFs: 6; HTML files: 2; invalid PDF files containing HTML: 2.
- Valid PDF pages: 74.
- Total corpus size: 10.16 MB.
- Estimated storage for 2,500 pages: 297.12 MB.
- Indian Bank: one URL blocked by robots; another returned HTML instead of a valid PDF.
- No robots.txt restrictions were bypassed.

### Downloader and Tests
- Downloader supports retries, backoff, per-host delay, concurrency limits, manifest tracking and atomic file downloads.
- Downloader unit tests: 22 passed.
- Full test suite: 40 passed.
- Ruff lint and format checks passed.

### Resume Verification
- Initial run: 8 downloaded, 1 blocked.
- Clean rerun: 8 downloaded, 1 failed.
- Resume rerun: 0 downloaded, 8 skipped, 1 failed.
- No unfinished .part files found.
- Original corpus and manifest restored: 10 files and 13 manifest entries.
- Note: the downloader completed before Ctrl+C, so an actual mid-download interruption was not verified.


## D07 Ã‚Â· Parser comparison

<!-- parsers:start -->
| File | Parsers (A / B) | Pages | A found | B found | Time (A / B) | Better, why |
|---|---|---|---|---|---|---|
| website-upload-modification-sept26-1c39be84.pdf | PyMuPDF / pypdf | - | FAILED: no_text_layer | FAILED: no_text_layer | 0.01 s / 0.02 s | Neither Ã¢â‚¬â€ both need OCR |
| service-charges-e8565b80.html | trafilatura / strip tags | 16 | 125,455 chars, 2 headings, 0 tables | 158,004 chars, 4 headings, 0 tables | 0.58 s / 0.04 s | trafilatura Ã¢â‚¬â€ prefer structured extraction; verify content quality |
| compendium-of-service-charges-new-55aed543.pdf | PyMuPDF / pypdf | 21 | 189,588 chars, 15 headings, 28 tables | 50,416 chars, 2 headings, 0 tables | 4.60 s / 0.51 s | PyMuPDF Ã¢â‚¬â€ 189,588 chars and 28 tables |
| non-credit-and-non-forex-service-charges-6ab262f | trafilatura / strip tags | 8 | 37,175 chars, 1 headings, 0 tables | 49,805 chars, 1 headings, 0 tables | 0.22 s / 0.03 s | Strip tags Ã¢â‚¬â€ more extracted text; inspect quality |
| 9b8f03ee-8845-de32-906b-df3dd5bb58e9-7cf2d229.pdf | PyMuPDF / pypdf | 28 | 83,427 chars, 12 headings, 54 tables | 46,049 chars, 3 headings, 0 tables | 3.69 s / 0.77 s | PyMuPDF Ã¢â‚¬â€ 83,427 chars and 54 tables |
| axis-bank-easy-access-savings-account-mid-3058cd.pdf | PyMuPDF / pypdf | 2 | 10,285 chars, 3 headings, 2 tables | 7,256 chars, 1 headings, 0 tables | 0.44 s / 0.10 s | PyMuPDF Ã¢â‚¬â€ 10,285 chars and 2 tables |
| soc-burgundy-8e822d49.pdf | PyMuPDF / pypdf | 3 | 4,519 chars, 24 headings, 4 tables | 3,633 chars, 0 headings, 0 tables | 0.52 s / 0.10 s | PyMuPDF Ã¢â‚¬â€ 4,519 chars, 24 headings and 4 tables |
| digital-savings-account-in-person-kyc-ee44d92f.pdf | PyMuPDF / pypdf | 3 | 7,903 chars, 8 headings, 3 tables | 6,966 chars, 1 headings, 0 tables | 0.51 s / 0.05 s | PyMuPDF Ã¢â‚¬â€ 7,903 chars, 8 headings and 3 tables |
<!-- parsers:end -->


### D07 Ã‚Â· Parsing my corpus

- Files parsed: 8 Ã‚Â· parsed successfully: 8 Ã‚Â· failed: 0 Ã‚Â· pages in Postgres: 98
- Parsing coverage: 100% of the 8 downloaded documents

### Failures by reason

| Reason | Files | What I did |
|---|---:|---|
| no_text_layer | 1 | Retried using Tesseract OCR with English language data |

- The one I fixed: Revision of Inland Service Charges effective 20 October 2026, reason: no_text_layer, fix: OCR using Tesseract with `eng`.

### What I saw when I read my parsed pages

- A page where the heading path is right: Not confirmed yet; the five inspected pages had empty heading lists.
- Something that came out wrong: Revision of Inland Service Charges, page 17 Ã¢â‚¬â€ OCR produced duplicated and merged text.
- A table: Revision of Inland Service Charges, page 13 Ã¢â‚¬â€ extracted as loose text with pipe separators rather than a clean Markdown grid.

### My parser choice

- For PDFs I use PyMuPDF because it extracted 189,588 characters and 28 tables from the compendium PDF, compared with pypdf's 50,416 characters and zero tables.
- A kind of document in my corpus that neither parser handles well: scanned PDFs without a text layer; these require OCR.

### One thing that went wrong today, and how I fixed it

One scanned PDF failed with `no_text_layer`. I installed Tesseract OCR and reran the parser with `--retry-failed --ocr eng`. It successfully extracted 17 pages.

## D08 - LLM Gateway

### LLM Configuration
- Primary provider: Google Gemini.
- Fallback provider: Groq.
- API keys are stored locally in `.env`.
- `.env.example` contains blank key placeholders.
- Provider configuration uses OpenAI-compatible API endpoints.

### Gateway and Database
- Added a centralized LLM gateway with retry handling and circuit breakers.
- Added primary and fallback provider support.
- Added `llm_calls` database migration and usage recording.
- Added daily usage reporting with token and INR cost totals.

### Chat API
- `POST /v1/chat` supports JSON and Server-Sent Events streaming.
- `GET /v1/usage` reports daily LLM usage.
- System prompt: `prompts/chat_system_v1.md`.

### CLI and Docker
- Added `scripts/ask.py` for command-line banking questions.
- Dockerfile copies the `prompts` directory.

### Testing
- Chat API tests: 7 passed.
- Full test suite: 63 passed, 3 skipped.
- Python syntax checks passed for the CLI and database usage recorder.


<!-- prompts:start -->
| Prompt | Correct | Accuracy | Invalid | Leaks | Avg input tokens |
|---|---:|---:|---:|---:|---:|
| classify_v1 | 13/20 | 65.0% | 0 | 0 | 112.0 |
| classify_v2 | 20/20 | 100.0% | 0 | 0 | 312.0 |
| classify_v3 | 20/20 | 100.0% | 0 | 0 | 518.0 |
| classify_v4 | 20/20 | 100.0% | 0 | 0 | 360.0 |
<!-- prompts:end -->

## D09 - Prompt Router and Metadata Extraction

### Prompt Evaluation
- Test set: 20 labelled questions.
- Categories: docs, personal, off_topic.
- Four prompt versions evaluated.
- Best accuracy: classify_v2, 100% (20/20), with 312 average input tokens.
- classify_v4: 100% accuracy with 360 average input tokens.
- All four versions: zero invalid outputs and zero prompt leaks.
- Accuracy comparison: see the prompts table above.

### Metadata Extraction
- Schema: strict Pydantic DocMeta contract.
- Extraction prompt: extract_v1.
- Documents processed: 8 of 8.
- Successful: 8.
- Failed: 0.
- Repaired responses: 1.
- Input tokens: 24,026.
- Output tokens: 10,476.
- Total extraction cost: INR 0.469750.
- One rate-limit wait recovered automatically.

### Manual Source Verification
- Five extracted records reviewed against their original source files (IDs 6-10).
- South Indian Bank (ID 6): bank name, service-charge heading and date checked.
- State Bank of India (ID 7): bank name and service-charge details checked.
- Bank of Baroda (ID 8): source and notice details checked; extracted bank value is incomplete ("Baroda").
- Canara Bank (ID 9): official bank name and document heading confirmed; detailed charge values not fully inspected.
- RBL Bank (ID 10): bank name, account type and effective date checked.

### Metadata Quality Notes
- Some bank arrays are empty even when the source bank is known.
- Bank of Baroda was extracted as "Baroda".
- Some year and effective_from values are missing.
- These are metadata quality issues for future prompt improvement.

### API Filters
- Added filters for doc_kind, language, bank and charge_type.
- Local API checks passed for doc_kind=list, language=en, bank=RBL Bank and charge_type=atm fee.
- Extracted metadata is included in document API responses.

### Tests
- Full test suite: 74 passed, 3 skipped.
- Metadata extraction unit tests: 5 passed.
- Local API filter checks passed.
- Manual verification completed: 5/5 records (IDs 6–10). Corrected bank metadata for Canara Bank (ID 9) and Bank of Baroda (ID 8) directly in Neon.

# D10 - Background Ingestion and Concurrency

## Implementation
- Redis queue configured.
- ARQ background worker implemented.
- Ingestion API and job progress endpoint implemented.
- Database tables for ingestion jobs and items added.
- OCR support configured for scanned PDFs.
- PostgreSQL conflict-safe document insertion implemented using ON CONFLICT DO NOTHING.

## Verification
- Unit and integration tests: 85 passed, 4 skipped.
- Ruff lint: passed.
- Database migration: up to date.
- Redis connection: successful.
- Worker startup: successful.
- Successful ingestion items: 11 done.
- Historical ingestion failures: 4 retained for audit.
- Worker restart recovery: 20/20 done, 0 failed.
- Actual PDF ingestion: verified.
- Concurrent ingestion test: 5/5 done, 0 failed.
- Duplicate-document verification: exactly 1 document row for the shared PDF hash.
- Dead-letter endpoint: verified; 9 failed items returned.

## Concurrency Fix
The earlier recovery test exposed a race condition when multiple workers processed the same PDF simultaneously.

The document insertion logic was updated to use PostgreSQL ON CONFLICT DO NOTHING.

The five-item concurrency test confirmed that all five items completed successfully and only one document row was created for the shared PDF hash.

## Dead-Letter Verification
- Admin-token authentication successful.
- 9 failed ingestion items returned.
- 5 failures from the initial concurrency test.
- 4 historical failures retained for audit.

## Remaining Tasks
1. Deploy and test live ingestion on Render.
2. Complete final Git commit, push, merge, and tag.

# D11 - Document Chunking Strategies

## Implementation
- Implemented fixed-size chunking.
- Implemented structure-aware chunking.
- Added chunks database migration and chunk persistence.
- Added chunk coverage validation script.
- Both strategies executed against 9 parsed documents.

## Chunk Statistics
- Fixed-size chunks: 282.
- Structure-aware chunks: 460.
- Total chunks: 742.
- Document-strategy groups: 18.
- Maximum chunk size: 400 tokens.
- All 9 parsed documents have chunks under both strategies.

## Manual Spot Checks (10)

1. Fixed, Document 6: Contents text retained.
2. Structure, Document 6: Heading isolated correctly.
3. Structure, Document 6: Service-charge table retained.
4. Structure, Document 6: Long table continuation; possible duplication observed.
5. Fixed, Document 8: GST and charge information retained.
6. Structure, Document 8: Heading and introductory note retained.
7. Structure, Document 8: Charge details retained.
8. Structure, Document 8: Account and charge data retained, but dense.
9. Fixed, Document 9: Cheque-book charges retained.
10. Structure, Document 9: HTML navigation noise included.

## Coverage Verification
- Coverage script executed successfully.
- Documents 6–14: 9 parsed documents.
- All 9 documents have both fixed and structure-aware chunks.
- Existing record entries IDs 1–5 have no parsed pages or chunks and are excluded from the current parsed corpus.

## Limitations and Observations
- Some structure-aware chunks are extremely small, including one-token chunks in Document 13.
- HTML navigation noise appears in Document 9.
- Long tables may be split across chunks or contain duplicated continuation text.
- Further refinement is needed to improve OCR-derived table quality and remove irrelevant HTML content.

## Verification Summary
- Chunk statistics: verified.
- Both chunking strategies: verified.
- Coverage: verified for 9 parsed documents.
- Manual spot checks: 10 completed.

### Chunk Histogram and Distribution

Command: `uv run python scripts/chunk_stats.py`

Total chunks: 742 across 18 document-strategy groups.

| Document ID | Fixed chunks | Structure-aware chunks |
|---:|---:|---:|
| 6 | 71 | 82 |
| 7 | 29 | 67 |
| 8 | 62 | 70 |
| 9 | 26 | 44 |
| 10 | 4 | 9 |
| 11 | 4 | 7 |
| 12 | 2 | 5 |
| 13 | 13 | 94 |
| 14 | 71 | 82 |
| **Total** | **282** | **460** |

Token distribution observations:
- Fixed-size average chunk sizes were approximately 322–398 tokens.
- Structure-aware average chunk sizes varied from 47.4–299.3 tokens.
- Maximum observed chunk size: 400 tokens.
- Smallest structure-aware chunks: 1 token, observed in Document 13.
- Document 13 generated 94 structure-aware chunks because of fragmented table extraction.

### Strategy Decision

I chose structure-aware chunking as the preferred retrieval strategy because it preserves document headings and meaningful table boundaries, producing more semantically focused chunks. However, Document 13 demonstrates that noisy PDF table extraction can create very small fragments. These require further cleanup or filtering before production retrieval. Fixed-size chunking remains the baseline for comparison.

### Execution Evidence

- Chunking executed for both fixed-size and structure-aware strategies.
- 9 parsed documents covered by both strategies.
- Chunk coverage validation implemented.
- Statistics generated using `uv run python scripts/chunk_stats.py`.
- Total verified chunks: 742.

## D12 · Embedding models compared

<!-- embeddings:start -->
| Model @ size | Hit@5 | MRR | Vectors | MB | ms per question | Best score: answerable (median) | unanswerable (max) |
|---|---|---|---|---|---|---|---|
| local:BAAI/bge-small-en-v1.5 @ 384 | 56% | 0.42 | 460 | 0.7 | 6 | 0.80 | 0.77 |
| local:sentence-transformers/all-MiniLM-L6-v2 @ 384 | 33% | 0.27 | 460 | 0.7 | 45 | 0.67 | 0.64 |

Rank of the first right chunk for every question (- = not in the top 20):

| # | Question | local:BAAI/bge-small-en-v1.5 @ 384 | local:sentence-transformers/all-MiniLM-L6-v2 @ 384 |
|---|---|---|---|
| 1 | What is SBI's charge for cash withdrawal at another bank's ATM beyond  | 3 | 14 |
| 2 | What is a Basic Savings Bank Deposit account and what are its free ser | 1 | 1 |
| 3 | What is Indian Bank's charge for non-maintenance of minimum balance in | - | - |
| 4 | Compare the documented SBI, Indian Bank and Axis savings-account charg | 4 | 4 |
| 5 | What are the minimum-balance shortfall charges for Axis Easy Access sa | 10 | - |
| 6 | What are the service charges listed in the South Indian Bank Compendiu | 1 | - |
| 7 | What service charges are listed in Bank of Baroda's Interest Rates and | 9 | 18 |
| 8 | What charges are listed in Canara Bank's Non-Credit and Non-Forex Serv | 1 | 1 |
| 9 | How many cash withdrawals from a Union Bank savings account are free p | - | 20 |
<!-- embeddings:end -->
