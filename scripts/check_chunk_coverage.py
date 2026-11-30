
import asyncio

from sqlalchemy import func, select

from chargecheck.config import get_settings
from chargecheck.db.models import Chunk, Document, Page
from chargecheck.db.session import make_engine, make_sessionmaker


async def main():
    engine = make_engine(get_settings())

    try:
        async with make_sessionmaker(engine)() as session:
            documents = (
                await session.scalars(
                    select(Document).order_by(Document.id)
                )
            ).all()

            print(
                "ID | TYPE | PAGES | FIXED | STRUCTURE | TITLE"
            )
            print("-" * 100)

            for doc in documents:
                pages = await session.scalar(
                    select(func.count(Page.id)).where(
                        Page.document_id == doc.id
                    )
                )

                counts = {}
                for strategy in ("fixed", "structure"):
                    counts[strategy] = await session.scalar(
                        select(func.count(Chunk.id)).where(
                            Chunk.document_id == doc.id,
                            Chunk.strategy == strategy,
                        )
                    )

                print(
                    f"{doc.id} | {doc.doc_type} | {pages} | "
                    f"{counts['fixed']} | {counts['structure']} | "
                    f"{doc.title}"
                )

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
