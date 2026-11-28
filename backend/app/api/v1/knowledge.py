"""Medical knowledge base ingestion, semantic RAG search, and educator review endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.licensing.dependencies import require_feature
from app.medical_knowledge.embeddings import LocalHashedSemanticEmbedder
from app.medical_knowledge.retriever import ensure_seed_knowledge, retrieve_knowledge
from app.models.knowledge import KnowledgeChunk
from app.schemas.instructor import (
    KnowledgeChunkCreate,
    KnowledgeChunkRead,
    KnowledgeSearchItem,
    KnowledgeSearchResponse,
)

router = APIRouter(prefix="/knowledge", tags=["medical-knowledge"])


@router.get("", response_model=list[KnowledgeChunkRead])
async def list_knowledge_chunks(
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[KnowledgeChunkRead]:
    """List verified and pending medical knowledge chunks (seeds open curriculum on first call)."""
    await ensure_seed_knowledge(db, settings)
    stmt = select(KnowledgeChunk).order_by(KnowledgeChunk.category.asc(), KnowledgeChunk.title.asc())
    if category:
        stmt = stmt.where(KnowledgeChunk.category == category)
    rows = list((await db.execute(stmt)).scalars().all())
    return [KnowledgeChunkRead.model_validate(r) for r in rows]


@router.get("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(
    q: str = Query(..., min_length=2, max_length=300),
    procedure_type: str | None = None,
    phase_id: str | None = None,
    category: str | None = None,
    limit: int = Query(default=4, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> KnowledgeSearchResponse:
    """Semantic vector search over cited educational medical knowledge."""
    results = await retrieve_knowledge(
        db=db,
        settings=settings,
        query=q,
        procedure_type=procedure_type,
        phase_id=phase_id,
        category=category,
        limit=limit,
    )
    return KnowledgeSearchResponse(
        query=q,
        items=[
            KnowledgeSearchItem(
                chunk=KnowledgeChunkRead.model_validate(r.chunk),
                score=r.score,
            )
            for r in results
        ],
        total=len(results),
    )


@router.post(
    "",
    response_model=KnowledgeChunkRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_feature("custom_knowledge_authoring"))],
)
async def ingest_knowledge_chunk(
    payload: KnowledgeChunkCreate,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> KnowledgeChunkRead:
    """Ingest an open-licensed or educator-authored medical knowledge chunk for RAG."""
    existing = await db.execute(
        select(KnowledgeChunk).where(KnowledgeChunk.slug == payload.slug)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Knowledge slug '{payload.slug}' already exists.",
        )

    embedder = LocalHashedSemanticEmbedder(dimension=settings.embedding_dimension)
    embedding = embedder.embed_text(
        f"{payload.title} {payload.category} {payload.phase_id or ''} {payload.content}"
    )

    chunk = KnowledgeChunk(
        slug=payload.slug.strip(),
        category=payload.category.strip(),
        procedure_type=payload.procedure_type.strip(),
        phase_id=payload.phase_id.strip() if payload.phase_id else None,
        title=payload.title.strip(),
        source_title=payload.source_title.strip(),
        author=payload.author.strip(),
        publication_or_edition=payload.publication_or_edition.strip(),
        url_or_identifier=payload.url_or_identifier.strip(),
        page_or_section=payload.page_or_section.strip(),
        license=payload.license.strip(),
        content=payload.content.strip(),
        embedding=embedding,
        educator_review_status="pending_educator_review",
    )
    db.add(chunk)
    await db.commit()
    await db.refresh(chunk)
    return KnowledgeChunkRead.model_validate(chunk)


@router.patch("/{chunk_id}/review", response_model=KnowledgeChunkRead)
async def review_knowledge_chunk(
    chunk_id: str,
    review_status: str = Query(
        default="verified_educational_content",
        pattern="^(verified_educational_content|pending_educator_review|rejected)$",
    ),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeChunkRead:
    """Educator review workflow for ingested knowledge chunks."""
    res = await db.execute(select(KnowledgeChunk).where(KnowledgeChunk.id == chunk_id))
    chunk = res.scalar_one_or_none()
    if chunk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge chunk not found.",
        )
    chunk.educator_review_status = review_status
    await db.commit()
    await db.refresh(chunk)
    return KnowledgeChunkRead.model_validate(chunk)
