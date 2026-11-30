
"""Create document chunks from pages already stored in PostgreSQL.

Examples:
    uv run python scripts/chunk_corpus.py
    uv run python scripts/chunk_corpus.py --strategy fixed
    uv run python scripts/chunk_corpus.py --strategy both
    uv run python scripts/chunk_corpus.py --limit 5
"""

import argparse
import asyncio
import time

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from chargecheck.config import get_settings
from chargecheck.db.chunks import ChunkRepository
from chargecheck.db.models import Document
from chargecheck.db.session import make_engine, make_sessionmaker
from chargecheck.ingest.chunk import chunk_document
from chargecheck.ingest.parse import ParsedDoc, ParsedPage


async def run(args: argparse.Namespace) -> int:
    settings = get_settings()
    engine = make_engine(settings)
    counts = {"processed": 0, "skipped": 0, "chunks": 0}
    started = time.perf_counter()

    strategies = (
        ["fixed", "structure"]
        if args.strategy == "both"
        else [args.strategy]
    )

    try:
        async with make_sessionmaker(engine)() as session:
            statement = (
                select(Document)
                .where(Document.doc_type != "record")
                .options(selectinload(Document.pages))
                .order_by(Document.id)
            )

            result = await session.scalars(statement)
            documents = result.unique().all()

            for document in documents[: args.limit or None]:
                if not document.pages:
                    counts["skipped"] += 1
                    continue

                parsed = ParsedDoc(
                    parser=document.metadata_.get("parser", "stored"),
                    kind=document.doc_type,
                    title=document.title,
                    pages=[
                        ParsedPage(
                            page_no=page.page_no,
                            text=page.text,
                            headings=page.headings or [],
                            tables=0,
                        )
                        for page in sorted(
                            document.pages, key=lambda item: item.page_no
                        )
                    ],
                )

                repository = ChunkRepository(session)

                for strategy in strategies:
                    if not args.force and await repository.exists(
                        document.id, strategy
                    ):
                        counts["skipped"] += 1
                        continue

                    chunks = chunk_document(
                        parsed,
                        strategy=strategy,
                        chunk_tokens=args.chunk_tokens,
                        chunk_overlap=args.chunk_overlap,
                    )

                    saved = await repository.replace_for_document(
                        document.id, strategy, chunks
                    )
                    await session.commit()
                    counts["chunks"] += saved

                counts["processed"] += 1
                print(
                    f"processed {document.id}: {document.title[:65]}",
                    flush=True,
                )

    finally:
        await engine.dispose()

    elapsed = time.perf_counter() - started
    print(
        f"documents={counts['processed']} "
        f"skipped={counts['skipped']} "
        f"chunks={counts['chunks']} "
        f"seconds={elapsed:.1f}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strategy",
        choices=["fixed", "structure", "both"],
        default="both",
    )
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--chunk-tokens", type=int, default=400)
    parser.add_argument("--chunk-overlap", type=int, default=60)
    parser.add_argument("--force", action="store_true")
    return asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
