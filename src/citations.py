"""Validation and generation of citations to retrieved chunks."""

from collections.abc import Sequence

from src.rag_models import AnswerStatement, Citation, GroundedStatement


def build_citations(
    statements: Sequence[AnswerStatement], retrieved_chunks: Sequence[dict]
) -> tuple[list[GroundedStatement], list[Citation]]:
    """Keep only verbatim supported sentences and create source citations."""
    chunks_by_id = {chunk["record_id"]: chunk for chunk in retrieved_chunks}
    citations_by_record: dict[str, Citation] = {}
    grounded_statements = []

    for statement in statements:
        chunk = chunks_by_id.get(statement.source_record_id)
        if not chunk or statement.text not in chunk["matching_text"]:
            continue

        record_id = statement.source_record_id
        if record_id not in citations_by_record:
            citation_id = f"C{len(citations_by_record) + 1}"
            citations_by_record[record_id] = Citation(
                citation_id=citation_id,
                document_id=chunk["document_id"],
                document_name=chunk["document_name"],
                source_type=chunk["source_type"],
                page_number=chunk["page_number"],
                chunk_index=chunk["chunk_index"],
                record_id=record_id,
                excerpt=chunk["matching_text"],
                similarity=float(chunk["similarity"]),
            )
        grounded_statements.append(
            GroundedStatement(
                text=statement.text,
                citation_ids=(citations_by_record[record_id].citation_id,),
            )
        )

    return grounded_statements, list(citations_by_record.values())
