"""Medical knowledge seeding and hybrid vector/pgvector semantic retrieval."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.medical_knowledge.embeddings import (
    LocalHashedSemanticEmbedder,
    cosine_similarity,
)
from app.medical_knowledge.seed_data import SEED_KNOWLEDGE_CHUNKS
from app.models.knowledge import KnowledgeChunk


@dataclass(frozen=True)
class RetrievedKnowledge:
    chunk: KnowledgeChunk
    score: float

    def to_reference_dict(self) -> dict[str, str]:
        return {
            "title": self.chunk.title,
            "source_title": self.chunk.source_title,
            "author": self.chunk.author,
            "publication_or_edition": self.chunk.publication_or_edition,
            "url_or_identifier": self.chunk.url_or_identifier,
            "page_or_section": self.chunk.page_or_section,
            "license": self.chunk.license,
            "educator_review_status": self.chunk.educator_review_status,
        }


async def ensure_seed_knowledge(db: AsyncSession, settings: Settings) -> int:
    """Idempotently seed or refresh cited open-educational medical knowledge chunks."""
    embedder = LocalHashedSemanticEmbedder(dimension=settings.embedding_dimension)
    existing_result = await db.execute(select(KnowledgeChunk))
    existing_by_slug = {c.slug: c for c in existing_result.scalars().all()}

    changed = 0
    for item in SEED_KNOWLEDGE_CHUNKS:
        slug = str(item["slug"])
        text_for_embedding = (
            f"{item['title']} {item['category']} {item.get('phase_id') or ''} {item['content']}"
        )
        existing = existing_by_slug.get(slug)
        if existing is not None:
            if existing.content != str(item["content"]) or existing.title != str(item["title"]):
                existing.title = str(item["title"])
                existing.content = str(item["content"])
                existing.embedding = embedder.embed_text(text_for_embedding)
                changed += 1
            continue

        chunk = KnowledgeChunk(
            slug=slug,
            category=str(item["category"]),
            procedure_type=str(item["procedure_type"]),
            phase_id=item["phase_id"],
            title=str(item["title"]),
            source_title=str(item["source_title"]),
            author=str(item["author"]),
            publication_or_edition=str(item["publication_or_edition"]),
            url_or_identifier=str(item["url_or_identifier"]),
            page_or_section=str(item["page_or_section"]),
            license=str(item["license"]),
            content=str(item["content"]),
            embedding=embedder.embed_text(text_for_embedding),
            educator_review_status="verified_educational_content",
        )
        db.add(chunk)
        changed += 1

    if changed > 0:
        await db.commit()
    return changed


async def retrieve_knowledge(
    db: AsyncSession,
    settings: Settings,
    query: str,
    procedure_type: str | None = None,
    phase_id: str | None = None,
    category: str | None = None,
    limit: int = 4,
) -> list[RetrievedKnowledge]:
    """Retrieve relevant cited medical knowledge using pgvector (Postgres) or cosine fallback (SQLite)."""
    await ensure_seed_knowledge(db, settings)

    embedder = LocalHashedSemanticEmbedder(dimension=settings.embedding_dimension)
    query_vec = embedder.embed_text(f"{query} {phase_id or ''} {category or ''}")

    stmt = select(KnowledgeChunk)
    if procedure_type and procedure_type != "general_surgical_education":
        stmt = stmt.where(KnowledgeChunk.procedure_type == procedure_type)
    if category:
        stmt = stmt.where(KnowledgeChunk.category == category)

    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"

    if dialect_name == "postgresql":
        distance_col = KnowledgeChunk.embedding.cosine_distance(query_vec).label("dist")
        pg_stmt = select(KnowledgeChunk, distance_col)
        if procedure_type and procedure_type != "general_surgical_education":
            pg_stmt = pg_stmt.where(KnowledgeChunk.procedure_type == procedure_type)
        if category:
            pg_stmt = pg_stmt.where(KnowledgeChunk.category == category)
        if phase_id:
            pg_stmt = pg_stmt.order_by(
                (KnowledgeChunk.phase_id == phase_id).desc(), distance_col.asc()
            )
        else:
            pg_stmt = pg_stmt.order_by(distance_col.asc())
        pg_stmt = pg_stmt.limit(limit)
        rows = (await db.execute(pg_stmt)).all()
        return [
            RetrievedKnowledge(chunk=row[0], score=round(max(0.0, 1.0 - float(row[1])), 4))
            for row in rows
        ]

    # SQLite local fallback: vector cosine similarity + exact phase/category boost
    chunks = list((await db.execute(stmt)).scalars().all())
    if not chunks and procedure_type:
        chunks = list((await db.execute(select(KnowledgeChunk))).scalars().all())

    scored: list[RetrievedKnowledge] = []
    for chunk in chunks:
        sim = cosine_similarity(query_vec, list(chunk.embedding))
        if phase_id and chunk.phase_id == phase_id:
            sim += 0.25
        if category and chunk.category == category:
            sim += 0.15
        scored.append(RetrievedKnowledge(chunk=chunk, score=round(sim, 4)))

    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:limit]
