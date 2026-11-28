"""Centralized entitlement and feature access-control policy for Surgical AI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FeatureTier = Literal["public", "trial_or_activated", "activated_only", "admin_only"]

ALL_APP_FEATURES: tuple[str, ...] = (
    "video_upload",
    "ffmpeg_processing",
    "lesson_generation",
    "ai_qa",
    "visual_annotations",
    "live_simulation",
    "live_narration",
    "simulation_recording",
    "combined_mp4_export",
    "custom_knowledge_authoring",
    "phase_annotation_import",
)


@dataclass(frozen=True)
class FeatureDefinition:
    key: str
    label: str
    tier: FeatureTier
    description: str


FEATURE_POLICY: dict[str, FeatureDefinition] = {
    "view_library": FeatureDefinition(
        key="view_library",
        label="Browse Library & Watch Saved Media",
        tier="public",
        description="View saved videos, study notes, extracted frames, session summaries, and download captions.",
    ),
    "video_upload": FeatureDefinition(
        key="video_upload",
        label="Upload Surgical / Simulation Videos",
        tier="trial_or_activated",
        description="Ingest new MP4/MOV procedure recordings into the workspace.",
    ),
    "ffmpeg_processing": FeatureDefinition(
        key="ffmpeg_processing",
        label="Timestamped Frame Extraction",
        tier="trial_or_activated",
        description="Run FFmpeg/FFprobe metadata probing, thumbnails, and frame extraction.",
    ),
    "lesson_generation": FeatureDefinition(
        key="lesson_generation",
        label="Curriculum-Guided Lesson & Narration",
        tier="trial_or_activated",
        description="Generate 7-stage curriculum scripts, offline WAV audio, and self-check MCQs.",
    ),
    "ai_qa": FeatureDefinition(
        key="ai_qa",
        label="RAG Surgical Instructor Q&A",
        tier="trial_or_activated",
        description="Ask cited educational questions grounded in evidence categories.",
    ),
    "visual_annotations": FeatureDefinition(
        key="visual_annotations",
        label="Interactive Overlay Annotations",
        tier="trial_or_activated",
        description="Author verified highlights, zoom magnifiers, and uncertainty callouts.",
    ),
    "live_simulation": FeatureDefinition(
        key="live_simulation",
        label="Live Webcam / Simulator Studio",
        tier="trial_or_activated",
        description="Run local camera simulation sessions, decoupled frame sampling, and 2D ArUco tracking.",
    ),
    "live_narration": FeatureDefinition(
        key="live_narration",
        label="Synchronized Live Instructor Narration",
        tier="trial_or_activated",
        description="Record live WAV narration on the shared session clock with synchronized replay.",
    ),
    "simulation_recording": FeatureDefinition(
        key="simulation_recording",
        label="Save Simulation Recordings & Replay",
        tier="trial_or_activated",
        description="Save local browser recordings into the immutable Post-Session Learning Mode.",
    ),
    "combined_mp4_export": FeatureDefinition(
        key="combined_mp4_export",
        label="Combined MP4 Bundle Export (Video + Narration + Captions)",
        tier="activated_only",
        description="FFmpeg muxing of original simulation video with timed instructor audio and soft subtitles.",
    ),
    "custom_knowledge_authoring": FeatureDefinition(
        key="custom_knowledge_authoring",
        label="Custom Curriculum Knowledge Authoring",
        tier="activated_only",
        description="Add institution-specific verified medical knowledge chunks into RAG retrieval.",
    ),
    "phase_annotation_import": FeatureDefinition(
        key="phase_annotation_import",
        label="Verified Phase Annotation Import",
        tier="activated_only",
        description="Bulk-import external educator or Cholec80 phase timelines.",
    ),
}


def compute_authorized_features(
    *,
    state: str,
    license_features: list[str] | None = None,
    judge_demo_features: list[str] | None = None,
) -> list[str]:
    """Compute centralized feature grants from entitlement state + license or judge-demo claims."""
    granted: list[str] = [
        k for k, v in FEATURE_POLICY.items() if v.tier == "public"
    ]
    if state == "ACTIVE":
        granted.extend(
            k for k, v in FEATURE_POLICY.items() if v.tier == "trial_or_activated"
        )
    elif state == "JUDGE_DEMO":
        demo_allowed = set(judge_demo_features) if judge_demo_features else set(ALL_APP_FEATURES)
        for k, v in FEATURE_POLICY.items():
            if v.tier == "public" or v.tier == "admin_only":
                continue
            if k in demo_allowed:
                granted.append(k)
    elif state == "ACTIVATED":
        allowed = set(license_features) if license_features else set(ALL_APP_FEATURES)
        for k, v in FEATURE_POLICY.items():
            if v.tier == "public":
                continue
            if k in allowed or v.tier == "trial_or_activated":
                granted.append(k)
    return list(dict.fromkeys(granted))
