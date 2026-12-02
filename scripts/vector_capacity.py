
"""Estimate vector storage at full corpus size using measured chunk counts.

Examples:
  uv run python scripts/vector_capacity.py --full-pages 3000 --dims 384
  uv run python scripts/vector_capacity.py --full-files 500 --dims 384

Counts real chunks per page or file, scales to the full corpus target,
and writes the result between the vectors markers in docs/CAPACITY.md.
"""

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import func, select

from chargecheck.config import get_settings
from chargecheck.db.models import Chunk, Page
from chargecheck.db.session import make_engine, make_sessionmaker

START, END = "<!-- vectors:start -->", "<!-- vectors:end -->"

# Gemini API list price, used only for a hypothetical API-cost estimate.
# Local BGE-small embeddings do not incur this API charge.
USD_PER_MILLION_TOKENS = 0.15


def megabytes(chunks: float, dims: int) -> float:
    """Raw vector storage: 4 bytes per dimension (float32)."""
    return chunks * dims * 4 / 1e6


async def measure(session, strategy: str) -> dict:
    kept = (
        Chunk.strategy == strategy,
        Chunk.kind != "parent",
    )

    chunks = (
        await session.scalar(
            select(func.count()).select_from(Chunk).where(*kept)
        )
        or 0
    )

    tokens = (
        await session.scalar(
            select(func.sum(Chunk.tokens)).where(*kept)
        )
        or 0
    )

    files = (
        await session.scalar(
            select(func.count(func.distinct(Chunk.document_id))).where(*kept)
        )
        or 0
    )

    chunked = select(Chunk.document_id).where(*kept)

    pages = (
        await session.scalar(
            select(func.count())
            .select_from(Page)
            .where(Page.document_id.in_(chunked))
        )
        or 0
    )

    return {
        "chunks": chunks,
        "tokens": tokens,
        "files": files,
        "pages": pages,
    }


def block(
    now: dict,
    unit: str,
    full: int,
    dims: int,
    usd_inr: float,
) -> str:
    per_unit = now["chunks"] / max(1, now[unit])
    projected_chunks = per_unit * full

    tokens_per_chunk = now["tokens"] / max(1, now["chunks"])
    projected_tokens = tokens_per_chunk * projected_chunks

    current_api_cost = (
        now["tokens"] / 1e6 * USD_PER_MILLION_TOKENS * usd_inr
    )
    projected_api_cost = (
        projected_tokens / 1e6 * USD_PER_MILLION_TOKENS * usd_inr
    )

    lines = [
        f"Measured today: {now['chunks']:,} chunks from "
        f"{now[unit]:,} {unit} = {per_unit:.1f} chunks per {unit[:-1]}, "
        f"{now['tokens']:,} tokens.",
        "",
        f"| | Today | Full target ({full:,} {unit}) |",
        "|---|---:|---:|",
        (
            f"| Chunks | {now['chunks']:,} "
            f"| {projected_chunks:,.0f} |"
        ),
        (
            f"| Vectors at {dims} dimensions | "
            f"{megabytes(now['chunks'], dims):.1f} MB "
            f"| {megabytes(projected_chunks, dims):.1f} MB |"
        ),
        (
            f"| Vectors at 3072 dimensions | "
            f"{megabytes(now['chunks'], 3072):.1f} MB "
            f"| {megabytes(projected_chunks, 3072):.1f} MB |"
        ),
        (
            f"| Vectors at 256 dimensions | "
            f"{megabytes(now['chunks'], 256):.1f} MB "
            f"| {megabytes(projected_chunks, 256):.1f} MB |"
        ),
        (
            "| Hypothetical Gemini API embedding cost "
            f"(not local BGE cost) | Rs {current_api_cost:.2f} "
            f"| Rs {projected_api_cost:.2f} |"
        ),
        "",
        (
            "Rule: raw vector storage = chunks x dimensions x 4 bytes "
            "(float32). Allow approximately the same again for index "
            "overhead; this is an estimate, not an exact measurement."
        ),
        (
            f"For 1,000,000 chunks at {dims} dimensions: "
            f"{megabytes(1_000_000, dims) / 1000:.2f} GB "
            "of raw vectors."
        ),
    ]

    return "\n".join(lines)


def write(path: Path, text_block: str) -> None:
    text = (
        path.read_text(encoding="utf-8")
        if path.exists()
        else "# Capacity\n"
    )

    body = f"{START}\n{text_block}\n{END}"

    if START in text and END in text:
        start_index = text.index(START)
        end_index = text.index(END) + len(END)

        text = text[:start_index] + body + text[end_index:]
    else:
        text = (
            text.rstrip("\n")
            + f"\n\n## Vectors (Day 12)\n\n{body}\n"
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


async def main_async(args: argparse.Namespace) -> int:
    settings = get_settings()

    unit, full = (
        ("pages", args.full_pages)
        if args.full_pages is not None
        else ("files", args.full_files)
    )

    # Use the explicitly requested dimensions, otherwise configured default.
    dims = args.dims if args.dims is not None else settings.embed_dims

    if dims <= 0:
        print("--dims must be greater than zero.", file=sys.stderr)
        return 2

    if full <= 0:
        print("The full corpus target must be greater than zero.", file=sys.stderr)
        return 2

    engine = make_engine(settings)

    try:
        async with make_sessionmaker(engine)() as session:
            now = await measure(session, settings.chunk_strategy)
    finally:
        await engine.dispose()

    if not now["chunks"]:
        print(
            "No chunks yet. Run: uv run python scripts/chunk_corpus.py",
            file=sys.stderr,
        )
        return 1

    text_block = block(
        now,
        unit,
        full,
        dims,
        settings.usd_inr,
    )

    print(text_block)
    write(Path(args.out), text_block)

    print(f"\nWritten to {args.out} between the vectors markers.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--full-pages",
        type=int,
        help="number of pages in the full corpus target",
    )
    group.add_argument(
        "--full-files",
        type=int,
        help="number of files in the full corpus target",
    )

    parser.add_argument(
        "--dims",
        type=int,
        default=None,
        help="embedding dimensions (defaults to configured EMBED_DIMS)",
    )

    parser.add_argument(
        "--out",
        default="docs/CAPACITY.md",
        help="output Markdown file",
    )

    return asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    sys.exit(main())
