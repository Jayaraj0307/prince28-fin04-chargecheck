
# ChargeCheck Corpus Capacity

## 1. Measured baseline

### Source corpus

- Measured PDF pages: 74
- Measured PDF size: 8.79 MB
- Average PDF size per page: 121.69 KB
- Target corpus: 2,500 pages
- Estimated PDF storage: 297.10 MB
- Estimated 10x PDF storage: 2,970.99 MB

### Production chunking baseline

Measured from the Docker PostgreSQL database, excluding test fixtures (document IDs 31 and 33):

- Chunking strategy: `structure`
- Production chunks: 465
- Unique chunk texts: 465
- Average tokens per chunk: 216
- Pages represented in chunks: 148
- Estimated production tokens: 100,440

The page count used for this measurement is the count of distinct document/page pairs represented by chunks. It may differ from the number of source PDF pages because some pages may not produce chunks.

### Embedding baseline

- Local model: `BAAI/bge-small-en-v1.5`
- Model dimensions: 384
- Vector element type: PostgreSQL `REAL` (float4)
- Raw vector payload: 384 × 4 = 1,536 bytes per vector
- Previously measured embedding run: 358 vectors
- Previously measured token count: 100,678
- Local embedding API cost: INR 0
- Docker embedding cache table: 16 KB when empty
- Docker cache rows at validation: 0

The 358-vector embedding run and the 465 production unique-text count are different snapshots. Do not treat the earlier embedding run as a complete embedding of the current production corpus.

## 2. Estimated capacity for 2,500 pages

Using the measured production chunk density:

- Chunks per page: 465 / 148 = 3.14
- Estimated chunks for 2,500 pages: approximately 7,855
- Estimated tokens: 7,855 × 216 = approximately 1.70 million
- Raw vector payload: 7,855 × 1,536 bytes = approximately 11.5 MiB

These figures assume the target corpus has similar document structure, page density, and average chunk length to the measured sample.

## 3. Embedding cost

The completed local embedding model runs on CPU and does not incur per-token API charges.

- Local embedding cost for the measured run: INR 0
- Estimated local embedding cost for the 2,500-page target: INR 0 in API fees
- Compute time, CPU usage, disk usage, and operational costs are not included.

The Gemini embedding API was not used for the completed corpus run because the API request was blocked by a billing restriction. A paid API cost estimate cannot be stated without a confirmed provider price and billing configuration.

## 4. PostgreSQL storage estimate

Each 384-dimensional float32 vector contains:

384 × 4 bytes = 1,536 bytes.

Estimated raw vector payload:

| Corpus | Estimated vectors | Raw vector payload |
|---|---:|---:|
| Current production baseline | 465 | 0.68 MiB |
| 2,500-page target | 7,855 | 11.5 MiB |
| 10x target corpus | 78,550 | 115 MiB |

Actual PostgreSQL storage will be larger because of row headers, primary-key indexes, page overhead, alignment, and table bloat.

The Docker cache table measured 16 KB while empty. This is a schema baseline, not a populated-table measurement.

The current implementation stores vectors as PostgreSQL `REAL[]`, not the pgvector `vector` type. No vector similarity index is currently established by this schema.

## 5. Least certain estimate

The least certain estimate is the extrapolation from the measured corpus to 2,500 pages.

Reasons:

- Only 148 production pages are represented in the measured chunk baseline.
- The target corpus may contain different document formats and layouts.
- Tables, scanned pages, OCR output, and repeated text can change chunk density.
- Unique-text counts can differ from total chunk counts.
- Average token length may vary significantly by bank and document type.

The 2,500-page estimates should be recalculated as more source documents are ingested.

## 6. Changes needed for 10x corpus growth

At approximately 25,000 pages:

- Plan for roughly 78,550 chunks using current measured density.
- Plan for roughly 115 MiB of raw vector payload.
- Allow additional PostgreSQL capacity for row, index, and maintenance overhead.
- Monitor cache hit rate and embedding throughput.
- Continue using batch embedding and token pacing.
- Keep model name and dimensions in the cache key to prevent mixing incompatible vectors.
- Preserve idempotent cache inserts to avoid paying twice for repeated text.
- Benchmark query performance before adding a vector index.
- Consider native pgvector storage and an appropriate ANN index if similarity search becomes a production requirement.
- Monitor database backups, vacuuming, and disk growth.

## 7. Known gaps and limitations

- The measured source PDF baseline is only 74 pages.
- Production chunk measurements cover 148 pages and 465 unique chunks.
- The full target corpus has not yet been ingested.
- The earlier 358-vector local embedding run is not the same snapshot as the current 465 unique production texts.
- Docker embedding cache was empty during storage validation.
- The 16 KB table size therefore does not represent populated vector storage.
- PDF storage estimates exclude HTML, metadata, database backups, and other non-PDF files.
- No paid API cost is included because the completed run used a local model.
- PostgreSQL storage estimates use raw vector payload and exclude database overhead.
- The target corpus may contain OCR failures, duplicate content, and different document layouts.

## 8. Validation status

- [x] Embedding implementation and local model run
- [x] Embedding cache migration applied to Docker PostgreSQL
- [x] Docker migration version verified
- [x] `embedding_cache` table verified
- [x] Vector column type verified as `REAL[]`
- [x] Empty Docker cache table size measured
- [x] Production chunk density measured excluding test fixtures
- [ ] Populated Docker embedding cache validation
- [ ] Full target corpus ingestion and remeasurement

## Vectors (Day 12)

<!-- vectors:start -->
Day 12 measurement: 460 chunks from 119 represented pages = 3.9 chunks per page, 95,215 tokens. This is a separate snapshot from the production baseline above.

| | Today | Full target (3,000 pages) |
|---|---:|---:|
| Chunks | 460 | 11,597 |
| Vectors at 384 dimensions | 0.7 MB | 17.8 MB |
| Vectors at 3072 dimensions | 5.7 MB | 142.5 MB |
| Vectors at 256 dimensions | 0.5 MB | 11.9 MB |
| Hypothetical Gemini API embedding cost (not local BGE cost) | Rs 1.36 | Rs 34.21 |

Rule: raw vector storage = chunks x dimensions x 4 bytes (float32). Allow approximately the same again for index overhead; this is an estimate, not an exact measurement.
For 1,000,000 chunks at 384 dimensions: 1.54 GB of raw vectors.
<!-- vectors:end -->
