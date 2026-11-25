"""Pydantic schemas and strict origin/coordinate validation for visual annotations."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

AnnotationType = Literal["arrow", "label", "box", "outline", "zoom_panel", "callout"]
AnnotationCategory = Literal["anatomy", "instrument", "region", "safety_callout"]
AnnotationSource = Literal[
    "cv_detection", "segmentation", "verified_annotation", "educator_callout"
]


class NormalizedPoint(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)


class AnnotationTarget(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)
    width: Optional[float] = Field(default=None, gt=0.0, le=1.0)
    height: Optional[float] = Field(default=None, gt=0.0, le=1.0)
    points: Optional[list[NormalizedPoint]] = Field(default=None, min_length=3, max_length=64)


class AnnotationCreate(BaseModel):
    timestamp: float = Field(..., ge=0.0)
    duration: float = Field(default=5.0, gt=0.0, le=300.0)
    type: AnnotationType = "arrow"
    category: AnnotationCategory = "region"
    target: Optional[AnnotationTarget] = None
    label: str = Field(..., min_length=1, max_length=200)
    explanation: Optional[str] = Field(default=None, max_length=1500)
    source: AnnotationSource = "verified_annotation"
    model_name: Optional[str] = Field(default=None, max_length=100)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    dim_background: bool = False
    zoom_factor: float = Field(default=2.0, ge=1.2, le=4.0)
    freeze_frame: bool = False

    @model_validator(mode="after")
    def validate_spatial_requirements(self) -> "AnnotationCreate":
        if self.type != "callout" and self.target is None:
            raise ValueError(
                f"Annotation type '{self.type}' requires normalized 'target' coordinates; "
                "use type='callout' when spatial localization is unavailable."
            )
        if self.type in ("box", "zoom_panel") and self.target is not None:
            if self.target.width is None or self.target.height is None:
                raise ValueError(
                    f"Annotation type '{self.type}' requires target.width and target.height."
                )
        if self.type == "outline" and self.target is not None:
            if not self.target.points:
                raise ValueError(
                    "Annotation type 'outline' requires target.points with at least 3 vertices."
                )
        return self


class AnnotationRead(BaseModel):
    id: str
    video_id: str
    timestamp: float
    duration: float
    type: AnnotationType
    category: AnnotationCategory
    target: Optional[AnnotationTarget] = None
    label: str
    explanation: Optional[str] = None
    source: AnnotationSource
    model_name: Optional[str] = None
    confidence: float
    dim_background: bool
    zoom_factor: float
    freeze_frame: bool
    created_at: datetime


class AnnotationListResponse(BaseModel):
    items: list[AnnotationRead]
    total: int


class AnnotationImportRequest(BaseModel):
    annotations: list[AnnotationCreate] = Field(..., min_length=1, max_length=500)
    replace_source: Optional[AnnotationSource] = None
