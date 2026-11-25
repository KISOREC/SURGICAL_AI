"""Canonical surgical phase taxonomies for laparoscopic education."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseDefinition:
    id: str
    index: int
    display_name: str
    cholec80_name: str
    color: str
    educational_summary: str


CHOLEC80_PHASES: tuple[PhaseDefinition, ...] = (
    PhaseDefinition(
        id="preparation",
        index=0,
        display_name="Preparation",
        cholec80_name="Preparation",
        color="#38bdf8",
        educational_summary="Initial laparoscopic inspection, port placement check, and gallbladder exposure.",
    ),
    PhaseDefinition(
        id="calot_triangle_dissection",
        index=1,
        display_name="Calot Triangle Dissection",
        cholec80_name="CalotTriangleDissection",
        color="#34d399",
        educational_summary="Dissection of the hepatocystic (Calot) triangle to clarify cystic duct and cystic artery anatomy.",
    ),
    PhaseDefinition(
        id="clipping_cutting",
        index=2,
        display_name="Clipping and Cutting",
        cholec80_name="ClippingCutting",
        color="#fbbf24",
        educational_summary="Securing and dividing the cystic duct and cystic artery after anatomical verification.",
    ),
    PhaseDefinition(
        id="gallbladder_dissection",
        index=3,
        display_name="Gallbladder Dissection",
        cholec80_name="GallbladderDissection",
        color="#a78bfa",
        educational_summary="Dissecting the gallbladder off the cystic plate (liver bed).",
    ),
    PhaseDefinition(
        id="gallbladder_packaging",
        index=4,
        display_name="Gallbladder Packaging",
        cholec80_name="GallbladderPackaging",
        color="#f472b6",
        educational_summary="Placing the resected gallbladder into a specimen retrieval bag.",
    ),
    PhaseDefinition(
        id="cleaning_coagulation",
        index=5,
        display_name="Cleaning and Coagulation",
        cholec80_name="CleaningCoagulation",
        color="#fb7185",
        educational_summary="Irrigation, suction, and hemostasis inspection of the operative bed.",
    ),
    PhaseDefinition(
        id="gallbladder_retraction",
        index=6,
        display_name="Gallbladder Retraction",
        cholec80_name="GallbladderRetraction",
        color="#2dd4bf",
        educational_summary="Extracting the specimen bag through a laparoscopic port site.",
    ),
)

PHASE_BY_ID: dict[str, PhaseDefinition] = {p.id: p for p in CHOLEC80_PHASES}
PHASE_BY_ALIAS: dict[str, PhaseDefinition] = {
    **{p.id.lower(): p for p in CHOLEC80_PHASES},
    **{p.cholec80_name.lower(): p for p in CHOLEC80_PHASES},
    **{p.display_name.lower(): p for p in CHOLEC80_PHASES},
}


def normalize_phase_label(raw_label: str) -> PhaseDefinition | None:
    """Normalize a Cholec80 or snake_case phase label to its canonical definition."""
    key = raw_label.strip().lower().replace("-", "_")
    if key in PHASE_BY_ALIAS:
        return PHASE_BY_ALIAS[key]
    compact = key.replace("_", "").replace(" ", "")
    for phase in CHOLEC80_PHASES:
        if compact == phase.cholec80_name.lower():
            return phase
    return None
