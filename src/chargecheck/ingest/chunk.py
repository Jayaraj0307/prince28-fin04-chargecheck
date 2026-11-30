
"""Create fixed-size and structure-aware chunks from parsed documents."""

import hashlib
import re
from dataclasses import dataclass, field

from chargecheck.ingest.parse import ParsedDoc, ParsedPage

WORD = re.compile(r"\S+")
HEADING = re.compile(r"^(#{1,6})\s+(.+)$")
FENCE = re.compile(r"^\s*(```|~~~)")
TABLE_SEPARATOR = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]+\s*$")


@dataclass
class ChunkData:
    ordinal: int
    kind: str
    page_no: int
    page_end: int
    headings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    tokens: int = 0
    sha256: str = ""
    text: str = ""


def _make_chunk(
    ordinal: int,
    text: str,
    page_no: int,
    page_end: int,
    headings: list[str],
    kind: str = "text",
) -> ChunkData:
    text = text.strip()
    return ChunkData(
        ordinal=ordinal,
        kind=kind,
        page_no=page_no,
        page_end=page_end,
        headings=list(headings),
        tokens=len(WORD.findall(text)),
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        text=text,
    )


def fixed_chunks(
    doc: ParsedDoc,
    chunk_tokens: int = 400,
    chunk_overlap: int = 60,
) -> list[ChunkData]:
    """Split text into fixed word windows, retaining page provenance."""
    if chunk_tokens < 1 or chunk_overlap < 0 or chunk_overlap >= chunk_tokens:
        raise ValueError("Require chunk_tokens > chunk_overlap >= 0")

    words: list[tuple[str, int, list[str]]] = []

    for page in doc.pages:
        for word in WORD.findall(page.text):
            words.append((word, page.page_no, page.headings))

    chunks = []
    step = chunk_tokens - chunk_overlap

    for start in range(0, len(words), step):
        window = words[start : start + chunk_tokens]
        if not window:
            break

        text = " ".join(item[0] for item in window)
        page_numbers = [item[1] for item in window]

        chunks.append(
            _make_chunk(
                ordinal=len(chunks),
                text=text,
                page_no=min(page_numbers),
                page_end=max(page_numbers),
                headings=window[0][2],
            )
        )

        if start + chunk_tokens >= len(words):
            break

    return chunks


def _blocks(page: ParsedPage):
    """Group consecutive lines into heading, table, code, list and text blocks."""
    current: list[str] = []
    current_kind = "text"
    in_code = False

    for line in page.text.splitlines():
        stripped = line.strip()

        if not stripped:
            if current:
                yield "\n".join(current), current_kind
                current = []
                current_kind = "text"
            continue

        if FENCE.match(line):
            if current and not in_code:
                yield "\n".join(current), current_kind
                current = []

            current.append(line)
            in_code = not in_code
            current_kind = "code"

            if not in_code:
                yield "\n".join(current), current_kind
                current = []
                current_kind = "text"
            continue

        if in_code:
            current.append(line)
            continue

        heading = HEADING.match(line)
        is_table = stripped.startswith("|") or bool(
            TABLE_SEPARATOR.match(line)
        )
        is_list = bool(re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line))

        kind = (
            "heading"
            if heading
            else "table"
            if is_table
            else "list"
            if is_list
            else "text"
        )

        if current and kind != current_kind:
            yield "\n".join(current), current_kind
            current = []

        current.append(line)
        current_kind = kind

    if current:
        yield "\n".join(current), current_kind


def structure_chunks(
    doc: ParsedDoc,
    chunk_tokens: int = 400,
) -> list[ChunkData]:
    """Keep document structure intact where possible; split oversized blocks."""
    if chunk_tokens < 1:
        raise ValueError("chunk_tokens must be positive")

    chunks: list[ChunkData] = []
    current: list[str] = []
    current_tokens = 0
    current_page = 1
    current_end = 1
    current_headings: list[str] = []
    current_kind = "text"
    pending_headings: list[str] = []

    def flush():
        nonlocal current, current_tokens

        if current:
            chunks.append(
                _make_chunk(
                    ordinal=len(chunks),
                    text="\n".join(current),
                    page_no=current_page,
                    page_end=current_end,
                    headings=current_headings,
                    kind=current_kind,
                )
            )
            current = []
            current_tokens = 0

    for page in doc.pages:
        for block, kind in _blocks(page):
            # Keep headings with the content that follows them.
            if kind == "heading":
                flush()
                pending_headings.append(block)
                continue

            prefix = "\n".join(pending_headings)
            combined = f"{prefix}\n{block}" if prefix else block
            combined_tokens = len(WORD.findall(combined))

            # Start a new chunk when the current one cannot fit this block.
            if current and current_tokens + combined_tokens > chunk_tokens:
                flush()

            # Tables and code blocks remain separate from ordinary text.
            if current and kind in {"table", "code"}:
                flush()

            if current and current_kind in {"table", "code"}:
                flush()

            # Split oversized blocks into bounded pieces.
            if combined_tokens > chunk_tokens:
                flush()
                words = combined.split()

                for start in range(0, len(words), chunk_tokens):
                    piece = " ".join(words[start : start + chunk_tokens])
                    chunks.append(
                        _make_chunk(
                            ordinal=len(chunks),
                            text=piece,
                            page_no=page.page_no,
                            page_end=page.page_no,
                            headings=page.headings,
                            kind=kind,
                        )
                    )

                pending_headings.clear()
                continue

            if not current:
                current_page = page.page_no
                current_end = page.page_no
                current_headings = list(page.headings)
                current_kind = (
                    "heading" if pending_headings and kind == "text" else kind
                )
            else:
                current_end = page.page_no

            current.append(combined)
            current_tokens += combined_tokens
            pending_headings.clear()

    # Preserve a trailing heading if it has no following content.
    if pending_headings:
        trailing = "\n".join(pending_headings)
        trailing_tokens = len(WORD.findall(trailing))

        if current and current_tokens + trailing_tokens > chunk_tokens:
            flush()

        if not current:
            current_page = doc.pages[-1].page_no if doc.pages else 1
            current_end = current_page
            current_headings = (
                list(doc.pages[-1].headings) if doc.pages else []
            )
            current_kind = "heading"

        current.append(trailing)
        current_tokens += trailing_tokens

    flush()
    return chunks


def chunk_document(
    doc: ParsedDoc,
    strategy: str = "structure",
    chunk_tokens: int = 400,
    chunk_overlap: int = 60,
) -> list[ChunkData]:
    """Chunk one parsed document using the selected strategy."""
    if strategy == "fixed":
        return fixed_chunks(doc, chunk_tokens, chunk_overlap)

    if strategy == "structure":
        return structure_chunks(doc, chunk_tokens)

    raise ValueError(f"Unknown chunk strategy: {strategy}")
