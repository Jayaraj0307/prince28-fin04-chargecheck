
"""Database operations for document chunks."""

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from chargecheck.db.models import Chunk
from chargecheck.ingest.chunk import ChunkData


class ChunkRepository:
    """Store and retrieve chunks for documents."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_for_document(
        self,
        document_id: int,
        strategy: str = "structure",
    ) -> list[Chunk]:
        result = await self.session.execute(
            select(Chunk)
            .where(
                Chunk.document_id == document_id,
                Chunk.strategy == strategy,
            )
            .order_by(Chunk.ordinal)
        )
        return list(result.scalars().all())

    async def exists(self, document_id: int, strategy: str) -> bool:
        result = await self.session.execute(
            select(Chunk.id)
            .where(
                Chunk.document_id == document_id,
                Chunk.strategy == strategy,
            )
            .limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def replace_for_document(
        self,
        document_id: int,
        strategy: str,
        chunks: list[ChunkData],
    ) -> int:
        """Replace one document's chunks for a strategy."""
        await self.session.execute(
            delete(Chunk).where(
                Chunk.document_id == document_id,
                Chunk.strategy == strategy,
            )
        )

        for item in chunks:
            self.session.add(
                Chunk(
                    document_id=document_id,
                    strategy=strategy,
                    ordinal=item.ordinal,
                    kind=item.kind,
                    page_no=item.page_no,
                    page_end=item.page_end,
                    headings=item.headings,
                    metadata_=item.metadata,
                    tokens=item.tokens,
                    sha256=item.sha256,
                    text=item.text,
                )
            )

        await self.session.flush()
        return len(chunks)
