
"""Summarize stored chunks by document and strategy."""

import asyncio

from sqlalchemy import func, select

from chargecheck.config import get_settings
from chargecheck.db.models import Chunk, Document
from chargecheck.db.session import make_engine, make_sessionmaker


async def main() -> None:
    engine = make_engine(get_settings())

    try:
        async with make_sessionmaker(engine)() as session:
            statement = (
                select(
                    Document.id,
                    Document.title,
                    Chunk.strategy,
                    func.count(Chunk.id).label("chunks"),
                    func.round(func.avg(Chunk.tokens), 1).label("avg_tokens"),
                    func.max(Chunk.tokens).label("max_tokens"),
                    func.min(Chunk.tokens).label("min_tokens"),
                )
                .join(Chunk, Chunk.document_id == Document.id)
                .group_by(Document.id, Document.title, Chunk.strategy)
                .order_by(Document.id, Chunk.strategy)
            )

            rows = (await session.execute(statement)).all()

            print("ID | STRATEGY | CHUNKS | AVG TOKENS | MIN | MAX | DOCUMENT")
            print("-" * 110)

            for row in rows:
                print(
                    f"{row.id} | {row.strategy} | {row.chunks} | "
                    f"{row.avg_tokens} | {row.min_tokens} | "
                    f"{row.max_tokens} | {row.title[:45]}"
                )

            print(f"\nDocument-strategy groups: {len(rows)}")
            print(f"Total chunks: {sum(row.chunks for row in rows)}")

            print("\nSAMPLE STRUCTURE CHUNKS")
            samples = await session.scalars(
                select(Chunk)
                .where(Chunk.strategy == "structure")
                .order_by(Chunk.document_id, Chunk.ordinal)
                .limit(10)
            )

            for chunk in samples:
                print(
                    f"\nDocument={chunk.document_id} "
                    f"ordinal={chunk.ordinal} "
                    f"tokens={chunk.tokens} kind={chunk.kind}"
                )
                print(chunk.text[:350].replace("\n", " "))

            print("\nSMALLEST STRUCTURE CHUNKS")
            smallest = await session.scalars(
                select(Chunk)
                .where(Chunk.strategy == "structure")
                .order_by(Chunk.tokens, Chunk.document_id)
                .limit(10)
            )

            for chunk in smallest:
                print(
                    f"\nDocument={chunk.document_id} "
                    f"tokens={chunk.tokens} kind={chunk.kind}"
                )
                print(chunk.text[:300].replace("\n", " "))

            print("\nDOCUMENT 13 STRUCTURE CHUNKS")
            doc13 = await session.scalars(
                select(Chunk)
                .where(
                    Chunk.document_id == 13,
                    Chunk.strategy == "structure",
                )
                .order_by(Chunk.ordinal)
                .limit(20)
            )

            for chunk in doc13:
                print(
                    f"\nordinal={chunk.ordinal} "
                    f"tokens={chunk.tokens} kind={chunk.kind}"
                )
                print(chunk.text[:500].replace("\n", " "))

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
