"""Educational self-check assessment questions grounded in curriculum taxonomy."""

from __future__ import annotations


def generate_self_check_questions(
    procedure_type: str, observed_phase_ids: list[str]
) -> list[dict[str, object]]:
    """Return structured educational review questions covering anatomy, instruments, terminology, and evidence."""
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
            "id": "q_calot_vs_hepatocystic",
            "question": (
                "How does the modern hepatocystic triangle differ from Calot's original 1891 triangle description?"
            ),
            "options": [
                "The hepatocystic triangle uses the inferior surface of the liver as its superior border, whereas Calot's original triangle used the cystic artery",
                "The hepatocystic triangle is located in the left upper quadrant near the spleen",
                "Calot's triangle contains the common bile duct as its superior border",
                "They refer to the specimen retrieval port site",
            ],
            "correct_index": 0,
            "explanation": (
                "Both share the cystic duct and common hepatic duct as lateral and medial borders, "
                "while the modern hepatocystic triangle extends superiorly to the inferior liver surface."
            ),
            "reference_slug": "anatomy-hepatocystic-triangle",
        },
        {
            "id": "q_instruments_role",
            "question": (
                "Which instrument pair is typically studied for occluding and then dividing the verified cystic duct and cystic artery?"
            ),
            "options": [
                "Endoscopic clip applier (clipper) followed by laparoscopic scissors",
                "Specimen retrieval bag followed by trocar cannula",
                "Suction-irrigator followed by insufflation tubing",
                "Atraumatic grasper alone without clips",
            ],
            "correct_index": 0,
            "explanation": (
                "During Clipping and Cutting, clips occlude the verified cystic duct and cystic artery "
                "before laparoscopic scissors divide between clips."
            ),
            "reference_slug": "instruments-laparoscopic-cholecystectomy",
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
        {
            "id": "q_terminology_rouviere",
            "question": (
                "What does Rouviere's sulcus indicate as a surgical anatomical landmark, and what is pneumoperitoneum?"
            ),
            "options": [
                "Rouviere's sulcus marks a plane above the common bile duct; pneumoperitoneum is CO2 insufflation creating laparoscopic workspace",
                "Rouviere's sulcus is the gallbladder fundus; pneumoperitoneum is bile drainage",
                "Rouviere's sulcus is a clip applier jaw; pneumoperitoneum is electrocautery",
                "Rouviere's sulcus is the umbilical trocar; pneumoperitoneum is specimen packaging",
            ],
            "correct_index": 0,
            "explanation": (
                "Rouviere's sulcus helps orient dissection safely above the plane of the common bile duct, "
                "while pneumoperitoneum provides visualization space."
            ),
            "reference_slug": "terminology-laparoscopic-cholecystectomy",
        },
        {
            "id": "q_evidence_distinction",
            "question": (
                "In Surgical AI, if an FFmpeg frame is extracted at 00:45 without a validated vision model, what does that prove?"
            ),
            "options": [
                "Only that a frame exists at 00:45; visual anatomy or instruments are NOT confirmed without a visual model or educator verification",
                "That the AI has inspected and confirmed Calot's triangle at 00:45",
                "That the surgeon is performing Clipping and Cutting at 00:45",
                "That the 7-stage curriculum automatically matches 00:45",
            ],
            "correct_index": 0,
            "explanation": (
                "Frame extraction confirms image availability at a timestamp only; automated visual "
                "interpretation requires a validated vision model or qualified educator verification."
            ),
            "reference_slug": "safety-simulation-ppe-checklist",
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
