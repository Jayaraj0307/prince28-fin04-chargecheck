import asyncio

from sqlalchemy import select

from chargecheck.config import get_settings
from chargecheck.db.models import Chunk, Document
from chargecheck.db.session import make_engine, make_sessionmaker


async def main():
    engine = make_engine(get_settings())
    try:
        async with make_sessionmaker(engine)() as session:
            statement = (
                select(Chunk, Document.title)
                .join(Document, Document.id == Chunk.document_id)
                .where(Chunk.document_id.in_([6, 8, 9, 13]))
                .order_by(Chunk.document_id, Chunk.strategy, Chunk.ordinal)
            )
            rows = (await session.execute(statement)).all()

            samples = []
            for row in rows:
                chunk, title = row
                if (
                    chunk.strategy == "fixed"
                    and chunk.ordinal == 0
                    or chunk.strategy == "structure"
                    and chunk.ordinal in [0, 4, 8]
                ):
                    samples.append((chunk, title))

            for i, (chunk, title) in enumerate(samples[:10], 1):
                print(f"\n{'=' * 70}")
                print(f"SPOT CHECK {i}")
                print(f"Document: {title}")
                print(f"ID: {chunk.document_id} | Strategy: {chunk.strategy}")
                print(f"Ordinal: {chunk.ordinal} | Kind: {chunk.kind}")
                print(f"Pages: {chunk.page_no}-{chunk.page_end}")
                print(f"Tokens: {chunk.tokens}")
                print(f"Headings: {chunk.headings}")
                print(f"TEXT:\n{chunk.text[:700]}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
