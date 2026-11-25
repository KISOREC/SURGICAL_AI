"""AI Surgical Instructor orchestrating RAG explanations, structured lessons, Q&A, and offline TTS."""

from __future__ import annotations

import asyncio
from pathlib import Path
import shutil

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessments.quiz_service import generate_self_check_questions
from app.core.config import Settings
from app.medical_knowledge.retriever import RetrievedKnowledge, retrieve_knowledge
from app.models.event import ExtractedFrame, SurgicalEvent
from app.models.narration import NarrationSegment
from app.models.video import Video
from app.narration.transcriber import transcribe_video_audio
from app.narration.tts_engine import TTSEngineError, get_tts_adapter
from app.phase_recognition.taxonomy import CHOLEC80_PHASES, PHASE_BY_ID
from app.schemas.instructor import (
    LessonOverviewResponse,
    NarrationSegmentRead,
    SelfCheckQuestion,
    StudentQuestionResponse,
)
from app.services.llm_adapter import (
    GroundedTemplateAdapter,
    OllamaLLMAdapter,
    format_knowledge_context,
)

EDUCATIONAL_DISCLAIMER = (
    "Educational and simulation-training content only. Not a clinical navigation tool "
    "or substitute for qualified surgical supervision."
)

INSTRUCTOR_SYSTEM_PROMPT = (
    "You are an experienced surgical educator teaching undergraduate medical students (MBBS) "
    "studying a recorded surgical procedure or simulation. Keep narration natural, clear, and "
    "pedagogically structured. Never fabricate anatomical coordinates, surgical instrument detections, "
    "surgeon intent, or unverified medical citations. Explicitly state uncertainty whenever visual "
    "evidence or validated model predictions are unavailable, and remind learners when checklists "
    "are general educational guidance rather than institution-specific rules."
)


def to_narration_read(seg: NarrationSegment) -> NarrationSegmentRead:
    return NarrationSegmentRead(
        id=seg.id,
        video_id=seg.video_id,
        order_index=seg.order_index,
        segment_type=seg.segment_type,
        phase_id=seg.phase_id,
        timestamp=seg.timestamp,
        duration_seconds=seg.duration_seconds,
        title=seg.title,
        script_text=seg.script_text,
        recommended_pause=seg.recommended_pause,
        uncertainty_notice=seg.uncertainty_notice,
        audio_url=(
            f"/api/v1/videos/{seg.video_id}/narration/{seg.id}/audio"
            if seg.audio_path
            else None
        ),
        tts_engine=seg.tts_engine,
        llm_provider=seg.llm_provider,
        verification_status=seg.verification_status,
        references=seg.references or [],
        created_at=seg.created_at,
    )


def _dedupe_references(items: list[RetrievedKnowledge]) -> list[dict[str, str]]:
    seen: set[str] = set()
    refs: list[dict[str, str]] = []
    for item in items:
        key = item.chunk.slug
        if key not in seen:
            seen.add(key)
            refs.append(item.to_reference_dict())
    return refs


async def generate_structured_lesson(
    db: AsyncSession,
    settings: Settings,
    video: Video,
    synthesize_audio: bool = True,
    use_ollama: bool = True,
) -> LessonOverviewResponse:
    """Build a complete structured educational lesson (intro, phases, recaps, summary, TTS)."""
    llm = OllamaLLMAdapter(settings) if use_ollama else GroundedTemplateAdapter()

    # Load actual DB events and frames (never invent observations)
    events_res = await db.execute(
        select(SurgicalEvent)
        .where(SurgicalEvent.video_id == video.id)
        .order_by(SurgicalEvent.timestamp.asc())
    )
    all_events = list(events_res.scalars().all())
    phase_events = [e for e in all_events if e.event_type == "phase_prediction"]

    frames_res = await db.execute(
        select(ExtractedFrame)
        .where(ExtractedFrame.video_id == video.id)
        .order_by(ExtractedFrame.timestamp_seconds.asc())
    )
    frame_count = len(list(frames_res.scalars().all()))

    # Retrieve core pre-lesson medical knowledge
    intro_knowledge = await retrieve_knowledge(
        db,
        settings,
        query="laparoscopic cholecystectomy anatomy instruments safety PPE stages",
        procedure_type=video.procedure_type,
        limit=5,
    )

    procedure_label = video.procedure_type.replace("_", " ")
    intro_fallback = (
        f"Welcome to today's surgical learning session on {video.title}. "
        f"Today we are studying {procedure_label} in an educational simulation context. "
        "Before we begin, we will review the learning objectives, relevant extrahepatic biliary anatomy, "
        "commonly used laparoscopic instruments, and the major procedural stages. "
        "As a general educational checklist—rather than institution-specific instructions—remember the role "
        "of appropriate personal protective equipment, including surgical masks, sterile gloves, gowns, "
        "and protective eyewear according to your training institution's protocol. "
        "Let's begin by orienting to the anatomy and visual field."
    )
    intro_prompt = (
        f"Lesson title: {video.title}\nProcedure: {procedure_label}\n"
        f"Context:\n{format_knowledge_context(intro_knowledge)}\n\n"
        "Write a concise, natural spoken pre-lesson introduction (120-160 words) covering objectives, "
        "anatomy, instruments, stages, and a general educational PPE checklist explicitly noted as not "
        "institution-specific."
    )
    intro_script, intro_provider = await llm.generate_educational_text(
        INSTRUCTOR_SYSTEM_PROMPT, intro_prompt, intro_fallback
    )

    draft_segments: list[dict] = [
        {
            "order_index": 0,
            "segment_type": "before_video",
            "phase_id": None,
            "timestamp": 0.0,
            "title": "Pre-Lesson Orientation & Safety Checklist",
            "script_text": intro_script,
            "recommended_pause": True,
            "uncertainty_notice": (
                "General educational PPE checklist; follow your local training institution protocol."
            ),
            "llm_provider": intro_provider,
            "references": _dedupe_references(intro_knowledge),
        }
    ]

    order_idx = 1
    observed_phase_ids: list[str] = []

    if phase_events:
        for ev in phase_events:
            phase_id = ev.phase_label or "unknown"
            observed_phase_ids.append(phase_id)
            phase_def = PHASE_BY_ID.get(phase_id)
            display_name = (
                phase_def.display_name
                if phase_def
                else phase_id.replace("_", " ").title()
            )
            phase_knowledge = await retrieve_knowledge(
                db,
                settings,
                query=f"{display_name} anatomy purpose critical view of safety",
                procedure_type=video.procedure_type,
                phase_id=phase_id,
                limit=3,
            )

            is_verified = ev.verification_status == "verified_annotation"
            conf_text = (
                "educator/dataset verified annotation"
                if is_verified
                else (
                    f"AI prediction (unverified, confidence {ev.phase_confidence:.0%})"
                    if ev.phase_confidence is not None
                    else "AI prediction (unverified)"
                )
            )
            uncertainty_notice = (
                None
                if is_verified
                else (
                    "Based on unverified AI phase prediction; confirm visually. "
                    "Surgeon intent and unmodeled structures cannot be inferred from video alone."
                )
            )
            if (
                not is_verified
                and ev.phase_confidence is not None
                and ev.phase_confidence < settings.phase_confidence_threshold
            ):
                uncertainty_notice = (
                    f"Low phase prediction confidence ({ev.phase_confidence:.0%}). "
                    "Treat this segment classification as uncertain."
                )

            knowledge_summary = " ".join(
                rk.chunk.content for rk in phase_knowledge[:2]
            )
            during_fallback = (
                f"At {ev.timestamp:.1f} seconds, we enter {display_name} ({conf_text}). "
                f"{phase_def.educational_summary if phase_def else ''} "
                f"{knowledge_summary} "
                + (
                    "Let's pause here and examine the anatomical relationships carefully."
                    if phase_id in ("calot_triangle_dissection", "clipping_cutting")
                    else "Observe how instrument traction and countertraction maintain clear visualization."
                )
            ).strip()

            during_prompt = (
                f"Timestamp: {ev.timestamp:.1f}s | Phase: {display_name} ({conf_text})\n"
                f"Retrieved medical knowledge:\n{format_knowledge_context(phase_knowledge)}\n\n"
                "Write a natural spoken educational narration segment (90-140 words) explaining what "
                "stage this is, why it matters, relevant anatomy, and uncertainty if unverified."
            )
            during_script, used_provider = await llm.generate_educational_text(
                INSTRUCTOR_SYSTEM_PROMPT, during_prompt, during_fallback
            )

            draft_segments.append(
                {
                    "order_index": order_idx,
                    "segment_type": "during_video",
                    "phase_id": phase_id,
                    "timestamp": ev.timestamp,
                    "title": f"Phase Lesson: {display_name}",
                    "script_text": during_script,
                    "recommended_pause": phase_id
                    in ("calot_triangle_dissection", "clipping_cutting"),
                    "uncertainty_notice": uncertainty_notice,
                    "llm_provider": used_provider,
                    "references": _dedupe_references(phase_knowledge),
                }
            )
            order_idx += 1

            # Structured Post-Phase Recap (Section 4 Feature 2)
            end_ts = round(ev.timestamp + (ev.duration_seconds or 0.0), 3)
            recap_fallback = (
                f"Phase recap for {display_name}. "
                f"What happened: {phase_def.educational_summary if phase_def else display_name}. "
                f"What we observed: Recording timestamp {ev.timestamp:.1f}s to {end_ts:.1f}s ({conf_text}). "
                "Why it is important: Establishing clear anatomical planes and hemostasis before advancing "
                "reduces risk of biliary or vascular injury. "
                "What medical students should review: Revisit the hepatocystic triangle landmarks, "
                "the Critical View of Safety criteria, and instrument roles before proceeding."
            )
            draft_segments.append(
                {
                    "order_index": order_idx,
                    "segment_type": "after_phase",
                    "phase_id": phase_id,
                    "timestamp": end_ts,
                    "title": f"Post-Phase Recap: {display_name}",
                    "script_text": recap_fallback,
                    "recommended_pause": True,
                    "uncertainty_notice": uncertainty_notice,
                    "llm_provider": GroundedTemplateAdapter.provider_name,
                    "references": _dedupe_references(phase_knowledge),
                }
            )
            order_idx += 1
    else:
        # Check optional video audio track via faster-whisper to ground commentary if speech exists
        video_file = settings.storage_path / video.storage_path
        audio_transcript = await asyncio.to_thread(
            transcribe_video_audio, video_file, settings
        )

        # Deliver a complete 7-stage curriculum-guided lesson paced across the video duration,
        # transparently labeled as curriculum-guided when no CV phase checkpoint is loaded.
        total_dur = float(video.duration_seconds or 140.0)
        stages = list(CHOLEC80_PHASES)
        step_sec = total_dur / max(1, len(stages))
        uncertain_msg = (
            "Curriculum-guided stage narration: no trained CV phase checkpoint is installed in "
            "models/phase/ yet, so stage timestamps are evenly paced educational guides rather than "
            "visually detected phase boundaries."
        )

        for idx, phase_def in enumerate(stages):
            observed_phase_ids.append(phase_def.id)
            stage_ts = round(idx * step_sec, 2)
            stage_end = round((idx + 1) * step_sec, 2)
            stage_knowledge = await retrieve_knowledge(
                db,
                settings,
                query=f"{phase_def.display_name} anatomy purpose instruments",
                procedure_type=video.procedure_type,
                phase_id=phase_def.id,
                limit=2,
            )
            matching_speech = [
                seg.text
                for seg in audio_transcript
                if stage_ts <= seg.start < stage_end
            ]
            speech_note = (
                f" Audio track observation in this interval: \"{' '.join(matching_speech[:2])}\"."
                if matching_speech
                else ""
            )
            knowledge_detail = " ".join(rk.chunk.content for rk in stage_knowledge[:1])
            script_text = (
                f"Stage {idx + 1} of {len(stages)}: {phase_def.display_name}. "
                f"{phase_def.educational_summary} {knowledge_detail}{speech_note}"
            ).strip()

            draft_segments.append(
                {
                    "order_index": order_idx,
                    "segment_type": "during_video",
                    "phase_id": phase_def.id,
                    "timestamp": stage_ts,
                    "title": f"Stage {idx + 1}: {phase_def.display_name}",
                    "script_text": script_text,
                    "recommended_pause": phase_def.id
                    in ("calot_triangle_dissection", "clipping_cutting"),
                    "uncertainty_notice": uncertain_msg,
                    "llm_provider": GroundedTemplateAdapter.provider_name,
                    "references": _dedupe_references(stage_knowledge),
                }
            )
            order_idx += 1

    # End-of-lesson procedural summary
    summary_knowledge = await retrieve_knowledge(
        db,
        settings,
        query="Critical View of Safety instruments hepatocystic triangle hemostasis",
        procedure_type=video.procedure_type,
        limit=4,
    )
    phases_recap_str = (
        ", ".join(
            PHASE_BY_ID[pid].display_name if pid in PHASE_BY_ID else pid
            for pid in dict.fromkeys(observed_phase_ids)
        )
        if observed_phase_ids
        else "No verified or predicted phases recorded yet (review the 7 standard stages in curriculum notes)"
    )
    end_ts = round(video.duration_seconds or 0.0, 3)
    summary_fallback = (
        f"End-of-lesson summary for {video.title}. "
        f"Phases covered: {phases_recap_str}. "
        "Key anatomical structures to retain: gallbladder fundus, infundibulum, cystic duct, cystic artery, "
        "common hepatic duct, common bile duct, cystic plate, and hepatocystic (Calot) triangle. "
        "Key instruments reviewed: atraumatic grasper, dissector/L-hook, endoscopic clip applier, "
        "scissors, suction-irrigator, and specimen retrieval bag. "
        "Complete the self-check questions below and review the cited references to consolidate your learning."
    )
    draft_segments.append(
        {
            "order_index": order_idx,
            "segment_type": "end_summary",
            "phase_id": None,
            "timestamp": end_ts,
            "title": "End-of-Lesson Summary & Key Takeaways",
            "script_text": summary_fallback,
            "recommended_pause": False,
            "uncertainty_notice": None,
            "llm_provider": GroundedTemplateAdapter.provider_name,
            "references": _dedupe_references(summary_knowledge),
        }
    )

    # Clear prior narrations & audio files for this video
    await db.execute(
        delete(NarrationSegment).where(NarrationSegment.video_id == video.id)
    )
    narration_dir = settings.narration_dir / video.id
    if narration_dir.exists():
        shutil.rmtree(narration_dir, ignore_errors=True)

    tts_engine_used: str | None = None
    audio_generated = 0
    tts_adapter = None
    if synthesize_audio:
        try:
            tts_adapter = get_tts_adapter(settings.tts_engine)
        except TTSEngineError:
            tts_adapter = None

    persisted_segments: list[NarrationSegment] = []
    for item in draft_segments:
        audio_rel: str | None = None
        audio_dur: float | None = None
        seg_tts_engine: str | None = None

        if tts_adapter is not None:
            wav_filename = f"segment_{item['order_index']:02d}.wav"
            wav_path = narration_dir / wav_filename
            try:
                audio_dur = await asyncio.to_thread(
                    tts_adapter.synthesize_to_wav,
                    item["script_text"],
                    wav_path,
                    settings.tts_rate_wpm,
                )
                audio_rel = f"narration/{video.id}/{wav_filename}"
                seg_tts_engine = tts_adapter.engine_name
                tts_engine_used = tts_adapter.engine_name
                audio_generated += 1
            except TTSEngineError:
                audio_rel = None
                audio_dur = None

        persisted_segments.append(
            NarrationSegment(
                video_id=video.id,
                order_index=item["order_index"],
                segment_type=item["segment_type"],
                phase_id=item["phase_id"],
                timestamp=item["timestamp"],
                duration_seconds=audio_dur,
                title=item["title"],
                script_text=item["script_text"],
                recommended_pause=item["recommended_pause"],
                uncertainty_notice=item["uncertainty_notice"],
                audio_path=audio_rel,
                tts_engine=seg_tts_engine,
                llm_provider=item["llm_provider"],
                verification_status="rag_grounded_educational",
                references=item["references"],
            )
        )

    db.add_all(persisted_segments)
    await db.commit()
    for seg in persisted_segments:
        await db.refresh(seg)

    questions = [
        SelfCheckQuestion(**q)
        for q in generate_self_check_questions(video.procedure_type, observed_phase_ids)
    ]
    all_refs = _dedupe_references(intro_knowledge + summary_knowledge)

    return LessonOverviewResponse(
        video_id=video.id,
        procedure_type=video.procedure_type,
        llm_provider=intro_provider,
        tts_engine=tts_engine_used,
        audio_generated_count=audio_generated,
        segments=[to_narration_read(s) for s in persisted_segments],
        questions=questions,
        references=all_refs,
        educational_disclaimer=EDUCATIONAL_DISCLAIMER,
    )


async def get_lesson_overview(
    db: AsyncSession, settings: Settings, video: Video
) -> LessonOverviewResponse:
    """Fetch existing generated narration segments and self-check questions for a video."""
    res = await db.execute(
        select(NarrationSegment)
        .where(NarrationSegment.video_id == video.id)
        .order_by(NarrationSegment.order_index.asc())
    )
    segments = list(res.scalars().all())

    events_res = await db.execute(
        select(SurgicalEvent).where(
            SurgicalEvent.video_id == video.id,
            SurgicalEvent.event_type == "phase_prediction",
        )
    )
    phase_ids = [
        e.phase_label for e in events_res.scalars().all() if e.phase_label
    ]
    questions = [
        SelfCheckQuestion(**q)
        for q in generate_self_check_questions(video.procedure_type, phase_ids)
    ]

    refs: list[dict] = []
    seen_titles: set[str] = set()
    for seg in segments:
        for ref in seg.references or []:
            key = str(ref.get("title", ""))
            if key and key not in seen_titles:
                seen_titles.add(key)
                refs.append(ref)

    if not refs:
        fallback_knowledge = await retrieve_knowledge(
            db, settings, query="laparoscopic cholecystectomy anatomy", limit=3
        )
        refs = _dedupe_references(fallback_knowledge)

    llm_provider = (
        segments[0].llm_provider
        if segments
        else GroundedTemplateAdapter.provider_name
    )
    tts_engine = next((s.tts_engine for s in segments if s.tts_engine), None)
    audio_count = sum(1 for s in segments if s.audio_path)

    return LessonOverviewResponse(
        video_id=video.id,
        procedure_type=video.procedure_type,
        llm_provider=llm_provider,
        tts_engine=tts_engine,
        audio_generated_count=audio_count,
        segments=[to_narration_read(s) for s in segments],
        questions=questions,
        references=refs,
        educational_disclaimer=EDUCATIONAL_DISCLAIMER,
    )


async def get_narration_audio_or_404(
    db: AsyncSession, settings: Settings, video_id: str, segment_id: str
) -> Path:
    res = await db.execute(
        select(NarrationSegment).where(
            NarrationSegment.id == segment_id,
            NarrationSegment.video_id == video_id,
        )
    )
    seg = res.scalar_one_or_none()
    if seg is None or not seg.audio_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Narration audio file is not available for this segment.",
        )
    candidate = (settings.storage_path / seg.audio_path).resolve()
    if settings.storage_path.resolve() not in candidate.parents or not candidate.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Narration WAV file is missing from local storage.",
        )
    return candidate


async def answer_student_question(
    db: AsyncSession,
    settings: Settings,
    video: Video,
    question: str,
    timestamp: float,
    use_ollama: bool = True,
) -> StudentQuestionResponse:
    """Answer a student question at a video timestamp using RAG + strict epistemic separation."""
    events_res = await db.execute(
        select(SurgicalEvent)
        .where(SurgicalEvent.video_id == video.id)
        .order_by(SurgicalEvent.timestamp.asc())
    )
    events = list(events_res.scalars().all())

    active_phase_event = next(
        (
            ev
            for ev in events
            if ev.event_type == "phase_prediction"
            and ev.timestamp <= timestamp <= ev.timestamp + (ev.duration_seconds or 0.0)
        ),
        None,
    )
    active_phase_id = active_phase_event.phase_label if active_phase_event else None

    nearby_frames = [
        ev
        for ev in events
        if ev.event_type == "frame_sample" and abs(ev.timestamp - timestamp) <= 3.0
    ]

    retrieved = await retrieve_knowledge(
        db,
        settings,
        query=question,
        procedure_type=video.procedure_type,
        phase_id=active_phase_id,
        limit=4,
    )

    visually_observed: list[str] = [
        f"Video '{video.title}' inspected around timestamp {timestamp:.2f}s "
        f"(resolution: {video.width}x{video.height} px)."
        if video.width and video.height
        else f"Video '{video.title}' inspected around timestamp {timestamp:.2f}s."
    ]
    if nearby_frames:
        visually_observed.append(
            f"{len(nearby_frames)} FFmpeg-extracted timestamped frame(s) exist within ±3s of {timestamp:.1f}s."
        )
    if active_phase_event and active_phase_event.verification_status == "verified_annotation":
        phase_def = PHASE_BY_ID.get(active_phase_event.phase_label or "")
        visually_observed.append(
            f"Human/dataset verified phase at {timestamp:.1f}s: "
            f"{phase_def.display_name if phase_def else active_phase_event.phase_label}."
        )

    ai_predictions: list[str] = []
    if active_phase_event and active_phase_event.verification_status == "unverified":
        phase_def = PHASE_BY_ID.get(active_phase_event.phase_label or "")
        conf = (
            f"{active_phase_event.phase_confidence:.0%}"
            if active_phase_event.phase_confidence is not None
            else "unknown"
        )
        ai_predictions.append(
            f"Unverified phase model prediction: "
            f"{phase_def.display_name if phase_def else active_phase_event.phase_label} "
            f"(confidence {conf}, model {active_phase_event.model_name})."
        )
    else:
        ai_predictions.append(
            "No AI phase or instrument detection predictions are active at this timestamp."
        )

    established_medical_knowledge = [
        f"{rk.chunk.title}: {rk.chunk.content} [{rk.chunk.source_title}, {rk.chunk.page_or_section}]"
        for rk in retrieved
    ]

    uncertain_or_unverified = [
        "Individual anatomical structure coordinates and instrument bounding boxes are not yet localized at this timestamp (Milestone 5 pending).",
        "A surgeon's clinical intent cannot be inferred solely from video observation.",
    ]
    if not active_phase_event:
        uncertain_or_unverified.insert(
            0,
            f"No verified or predicted surgical phase is assigned at {timestamp:.1f}s.",
        )

    fallback_summary = (
        f"Educational response for timestamp {timestamp:.1f}s: "
        + (
            retrieved[0].chunk.content
            if retrieved
            else "No matching knowledge base entry was found for this query."
        )
    )

    llm = OllamaLLMAdapter(settings) if use_ollama else GroundedTemplateAdapter()
    qa_prompt = (
        f"Student question at {timestamp:.1f}s: {question}\n"
        f"Observed context: {'; '.join(visually_observed)}\n"
        f"AI predictions: {'; '.join(ai_predictions)}\n"
        f"Retrieved medical knowledge:\n{format_knowledge_context(retrieved)}\n\n"
        "Provide a clear, concise educational answer (80-130 words) grounded strictly in the "
        "retrieved medical knowledge above, noting any uncertainty."
    )
    answer_summary, provider = await llm.generate_educational_text(
        INSTRUCTOR_SYSTEM_PROMPT, qa_prompt, fallback_summary
    )

    return StudentQuestionResponse(
        video_id=video.id,
        timestamp=timestamp,
        question=question,
        answer_summary=answer_summary,
        visually_observed=visually_observed,
        ai_predictions=ai_predictions,
        established_medical_knowledge=established_medical_knowledge,
        uncertain_or_unverified=uncertain_or_unverified,
        references=_dedupe_references(retrieved),
        llm_provider=provider,
        educational_disclaimer=EDUCATIONAL_DISCLAIMER,
    )
