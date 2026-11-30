
from chargecheck.ingest.chunk import (
    chunk_document,
    fixed_chunks,
    structure_chunks,
)
from chargecheck.ingest.parse import ParsedDoc, ParsedPage


def make_doc(text: str, pages: int = 1) -> ParsedDoc:
    parts = text.split("\f")
    parsed_pages = [
        ParsedPage(i + 1, part, headings=["Fees"])
        for i, part in enumerate(parts)
    ]
    return ParsedDoc("test", "text", "Test document", parsed_pages)


def test_fixed_chunks_respect_size():
    doc = make_doc(" ".join(f"word{i}" for i in range(950)))
    chunks = fixed_chunks(doc, chunk_tokens=400, chunk_overlap=60)
    assert len(chunks) == 3
    assert all(chunk.tokens <= 400 for chunk in chunks)


def test_fixed_chunks_have_overlap():
    doc = make_doc(" ".join(f"word{i}" for i in range(500)))
    chunks = fixed_chunks(doc, chunk_tokens=100, chunk_overlap=20)
    first = chunks[0].text.split()
    second = chunks[1].text.split()
    assert first[-20:] == second[:20]


def test_fixed_chunks_preserve_page_numbers():
    doc = make_doc("one two\fthree four")
    chunks = fixed_chunks(doc, chunk_tokens=2, chunk_overlap=0)
    assert chunks[0].page_no == 1
    assert chunks[-1].page_end == 2


def test_fixed_empty_document():
    assert fixed_chunks(make_doc("")) == []


def test_fixed_invalid_overlap():
    doc = make_doc("some text")
    try:
        fixed_chunks(doc, chunk_tokens=10, chunk_overlap=10)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")


def test_structure_preserves_heading():
    doc = make_doc("# Minimum Balance\n\nMinimum balance is Rs 500.")
    chunks = structure_chunks(doc)
    assert any(chunk.kind == "heading" for chunk in chunks)


def test_structure_preserves_table():
    doc = make_doc(
        "| Service | Charge |\n"
        "|---|---|\n"
        "| ATM | Rs 20 |"
    )
    chunks = structure_chunks(doc)
    assert any(chunk.kind == "table" for chunk in chunks)


def test_structure_preserves_list():
    doc = make_doc("- NEFT\n- RTGS\n- IMPS")
    chunks = structure_chunks(doc)
    assert any(chunk.kind == "list" for chunk in chunks)


def test_structure_preserves_code():
    doc = make_doc("```python\nprint('hello')\n```")
    chunks = structure_chunks(doc)
    assert any(chunk.kind == "code" for chunk in chunks)


def test_structure_splits_oversized_block():
    doc = make_doc(" ".join(f"word{i}" for i in range(900)))
    chunks = structure_chunks(doc, chunk_tokens=100)
    assert len(chunks) == 9
    assert all(chunk.tokens <= 100 for chunk in chunks)


def test_structure_preserves_page_provenance():
    doc = make_doc("first page\fsecond page")
    chunks = structure_chunks(doc)
    assert chunks[0].page_no == 1
    assert chunks[-1].page_end == 2


def test_structure_empty_document():
    assert structure_chunks(make_doc("")) == []


def test_chunk_document_fixed_dispatch():
    doc = make_doc("hello world")
    assert chunk_document(doc, strategy="fixed") == fixed_chunks(doc)


def test_chunk_document_structure_dispatch():
    doc = make_doc("hello world")
    assert chunk_document(doc, strategy="structure") == structure_chunks(doc)


def test_unknown_strategy():
    doc = make_doc("hello world")
    try:
        chunk_document(doc, strategy="unknown")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")


def test_chunk_hash_is_stable():
    doc = make_doc("Charge for ATM withdrawal")
    first = structure_chunks(doc)
    second = structure_chunks(doc)
    assert first[0].sha256 == second[0].sha256
