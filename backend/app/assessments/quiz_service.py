"""Educational self-check assessment questions grounded in curriculum taxonomy."""

from __future__ import annotations


def generate_self_check_questions(
    procedure_type: str, observed_phase_ids: list[str]
) -> list[dict[str, object]]:
    """Return structured educational review questions tied to observed/studied phases."""
    questions: list[dict[str, object]] = [
        {
            "id": "q_cvs_criteria",
            "question": (
                "Which three anatomical criteria define the Critical View of Safety (CVS) "
                "during laparoscopic cholecystectomy education?"
            ),
            "options": [
                "Cleared hepatocystic triangle, lower third of gallbladder separated from cystic plate, and only two structures (cystic duct & cystic artery) entering the gallbladder",
                "Immediate clipping of the largest tubular duct seen near the duodenum",
                "Dividing the common hepatic duct prior to inspecting the cystic artery",
                "Extracting the gallbladder before inspecting hemostasis",
            ],
            "correct_index": 0,
            "explanation": (
                "SAGES Safe Cholecystectomy teaches the three CVS criteria to confirm cystic duct and "
                "cystic artery identity before any clipping or division."
            ),
            "reference_slug": "safety-critical-view-of-safety",
        },
        {
            "id": "q_calot_boundaries",
            "question": (
                "Which three borders define the hepatocystic (Calot) triangle?"
            ),
            "options": [
                "Inferior liver surface, cystic duct, and common hepatic duct",
                "Stomach lesser curvature, spleen, and left hepatic vein",
                "Right kidney, ascending colon, and portal vein",
                "Diaphragm, falciform ligament, and umbilical port",
            ],
            "correct_index": 0,
            "explanation": (
                "The hepatocystic triangle is bounded superiorly by the inferior liver surface, "
                "laterally/inferiorly by the cystic duct, and medially by the common hepatic duct."
            ),
            "reference_slug": "anatomy-hepatocystic-triangle",
        },
        {
            "id": "q_specimen_packaging",
            "question": (
                "Why is a specimen retrieval bag used during the gallbladder packaging and retraction stages?"
            ),
            "options": [
                "To contain bile, gallstones, and resected tissue and prevent port-site contamination during extraction",
                "To inflate pneumoperitoneum inside the abdominal cavity",
                "To replace surgical clips on the cystic artery",
                "To measure liver bed coagulation depth",
            ],
            "correct_index": 0,
            "explanation": (
                "Containing the resected gallbladder inside a retrieval pouch protects the abdominal wall "
                "tract from bile/stone spillage and tissue contact."
            ),
            "reference_slug": "phase-gallbladder-packaging",
        },
    ]

    if "clipping_cutting" in observed_phase_ids or procedure_type == "laparoscopic_cholecystectomy":
        questions.append(
            {
                "id": "q_clipping_purpose",
                "question": (
                    "What is the primary educational rationale for secure clipping of both the cystic duct "
                    "and cystic artery prior to division?"
                ),
                "options": [
                    "Preventing postoperative bile leak from the cystic duct stump and hemorrhage from the cystic artery",
                    "Increasing gallbladder contraction via cholecystokinin",
                    "Eliminating the need for final subhepatic hemostasis inspection",
                    "Creating pneumoperitoneum in the peritoneal cavity",
                ],
                "correct_index": 0,
                "explanation": (
                    "Verified occlusion of the cystic duct and artery prevents bile leakage and arterial bleeding."
                ),
                "reference_slug": "phase-clipping-cutting",
            }
        )

    return questions
