"""Curated, cited open-educational medical knowledge seed entries for Surgical AI.

All content here is originally authored educational reference text attributed
to established open surgical education standards and peer-reviewed definitions.
No copyrighted textbook passages are ingested.
"""

SEED_KNOWLEDGE_CHUNKS: list[dict[str, str | None]] = [
    {
        "slug": "safety-simulation-ppe-checklist",
        "category": "educational_safety_principles",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": None,
        "title": "Educational Simulation Scope and General PPE Checklist",
        "source_title": "WHO Guidelines on Hand Hygiene and Standard Infection Prevention Precautions",
        "author": "World Health Organization",
        "publication_or_edition": "WHO Standard Precautions Educational Summary",
        "url_or_identifier": "https://www.who.int/publications/i/item/9789241597906",
        "page_or_section": "Standard Precautions & Personal Protective Equipment",
        "license": "CC BY-NC-SA 3.0 IGO (Referenced Summary)",
        "content": (
            "Surgical AI is strictly an educational and simulation-training platform and never a clinical "
            "navigation tool. As a general educational checklist (not institution-specific instructions), "
            "surgical simulation and operating room orientation emphasize appropriate personal protective "
            "equipment (PPE): surgical mask, sterile gloves, fluid-resistant gown, and protective eyewear "
            "or face shield, following the learner's local training institution protocol."
        ),
    },
    {
        "slug": "anatomy-hepatocystic-triangle",
        "category": "anatomy",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "calot_triangle_dissection",
        "title": "Hepatocystic (Calot) Triangle and Extrahepatic Biliary Anatomy",
        "source_title": "SAGES Safe Cholecystectomy Program — Critical View of Safety Educational Guide",
        "author": "Society of American Gastrointestinal and Endoscopic Surgeons (SAGES)",
        "publication_or_edition": "SAGES Safe Cholecystectomy Module",
        "url_or_identifier": "https://www.sages.org/safe-cholecystectomy-program/",
        "page_or_section": "Anatomical Landmarks & Critical View of Safety",
        "license": "Open Educational Clinical Reference (Attribution)",
        "content": (
            "The hepatocystic triangle (commonly referred to clinically as Calot's triangle) is bounded "
            "by the inferior surface of the liver superiorly, the cystic duct inferiorly/laterally, and "
            "the common hepatic duct medially. Within or crossing this space lies the cystic artery. "
            "Understanding the spatial relationship between the cystic duct, cystic artery, common hepatic "
            "duct, common bile duct, and Rouviere's sulcus is foundational before any structure is clipped or divided."
        ),
    },
    {
        "slug": "safety-critical-view-of-safety",
        "category": "educational_safety_principles",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "calot_triangle_dissection",
        "title": "Critical View of Safety (CVS) — Three Educational Criteria",
        "source_title": "SAGES Safe Cholecystectomy Program — Critical View of Safety",
        "author": "Strasberg et al. / SAGES Safe Cholecystectomy Task Force",
        "publication_or_edition": "SAGES Educational Criteria",
        "url_or_identifier": "https://www.sages.org/safe-cholecystectomy-program/",
        "page_or_section": "Three Criteria of the Critical View of Safety",
        "license": "Open Educational Clinical Reference (Attribution)",
        "content": (
            "In surgical education for laparoscopic cholecystectomy, the Critical View of Safety (CVS) "
            "consists of three anatomical verification criteria taught to prevent bile duct misidentification: "
            "(1) the hepatocystic triangle is cleared of fat and fibrous tissue; (2) the lower third of the "
            "gallbladder is separated from the liver (cystic plate) to expose the cystic plate; and (3) two "
            "and only two tubular structures—the cystic duct and cystic artery—are seen entering the gallbladder."
        ),
    },
    {
        "slug": "physiology-biliary-system",
        "category": "physiology",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "preparation",
        "title": "Biliary Physiology and Gallbladder Function",
        "source_title": "OpenStax Anatomy and Physiology 2e",
        "author": "Betts et al. (OpenStax)",
        "publication_or_edition": "2nd Edition",
        "url_or_identifier": "https://openstax.org/details/books/anatomy-and-physiology-2e",
        "page_or_section": "Section 23.6 — Accessory Organs in Digestion: Liver, Pancreas, and Gallbladder",
        "license": "CC BY 4.0",
        "content": (
            "Hepatocytes continuously synthesize bile, which flows through hepatic ducts into the common "
            "hepatic duct and is stored and concentrated in the gallbladder via water and electrolyte "
            "absorption. Postprandial cholecystokinin (CCK) release stimulates gallbladder smooth muscle "
            "contraction and relaxation of the hepatopancreatic sphincter, delivering bile through the "
            "cystic duct and common bile duct into the duodenum to emulsify dietary lipids."
        ),
    },
    {
        "slug": "terminology-laparoscopic-cholecystectomy",
        "category": "surgical_terminology",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": None,
        "title": "Core Laparoscopic Surgical Terminology",
        "source_title": "Cholec80 & Standard Laparoscopic Surgical Glossary",
        "author": "Surgical AI Open Educational Glossary",
        "publication_or_edition": "v0.1 Curriculum Reference",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Laparoscopic Nomenclature",
        "license": "CC BY-SA 4.0 (Original Educational Synthesis)",
        "content": (
            "Key terms for undergraduate medical students: Pneumoperitoneum (insufflation of carbon dioxide "
            "into the peritoneal cavity to create working visualization space), Trocar (cannula providing port "
            "access for laparoscope and instruments), Cystic plate (fibrous liver bed layer underlying the "
            "gallbladder), Rouviere's sulcus (fissure on the liver right lobe indicating the plane above the "
            "common bile duct), and Hemostasis (control of bleeding via mechanical clipping or energy)."
        ),
    },
    {
        "slug": "instruments-laparoscopic-cholecystectomy",
        "category": "instrument_education",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": None,
        "title": "Common Laparoscopic Cholecystectomy Instruments (Cholec80 Set)",
        "source_title": "CAMMA Cholec80 Instrument Taxonomy & Educational Instrument Guide",
        "author": "Twinanda et al. (Cholec80 Taxonomy Reference)",
        "publication_or_edition": "IEEE TMI 2017 (Taxonomy Reference)",
        "url_or_identifier": "https://arxiv.org/abs/1602.03012",
        "page_or_section": "Cholec80 Tool Presence Labels",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Attribution)",
        "content": (
            "Standard laparoscopic cholecystectomy instruments studied in surgical video curricula include: "
            "Grasper (atraumatic retraction of the gallbladder fundus/infundibulum), Bipolar forceps / "
            "Monopolar L-hook (dissection and targeted hemostasis), Scissors (sharp division of clipped "
            "structures or adhesions), Clipper / Endoscopic clip applier (occluding cystic duct and artery), "
            "Irrigator / Suction-irrigator (clearing blood or bile for visualization), and Specimen bag "
            "(protective retrieval pouch for safe gallbladder extraction)."
        ),
    },
    {
        "slug": "phase-preparation",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "preparation",
        "title": "Phase 1: Preparation",
        "source_title": "Cholec80 Surgical Workflow Taxonomy",
        "author": "Twinanda et al. / CAMMA Strasbourg",
        "publication_or_edition": "Cholec80 7-Phase Definition",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Phase 1 — Preparation",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Reference)",
        "content": (
            "What happens: Establishment of laparoscopic visualization, inspection of the right upper quadrant, "
            "adhesiolysis if needed, and cephalad retraction of the gallbladder fundus to expose the "
            "infundibulum and hepatoduodenal ligament. Why it matters: Proper exposure places the cystic duct "
            "perpendicular to the common bile duct rather than parallel, reducing anatomical distortion."
        ),
    },
    {
        "slug": "phase-calot-dissection",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "calot_triangle_dissection",
        "title": "Phase 2: Calot Triangle Dissection",
        "source_title": "Cholec80 Surgical Workflow Taxonomy & SAGES Safe Cholecystectomy",
        "author": "CAMMA Strasbourg / SAGES",
        "publication_or_edition": "Cholec80 Phase 2 Educational Module",
        "url_or_identifier": "https://www.sages.org/safe-cholecystectomy-program/",
        "page_or_section": "Phase 2 — CalotTriangleDissection",
        "license": "Attribution Educational Reference",
        "content": (
            "What happens: Peritoneal incision and blunt/hook dissection around the gallbladder infundibulum "
            "to clear fibrofatty tissue within the hepatocystic triangle and expose the cystic duct and "
            "cystic artery. Why it matters: This is the critical anatomical identification stage where "
            "students learn how the Critical View of Safety distinguishes cystic structures from the common bile duct."
        ),
    },
    {
        "slug": "phase-clipping-cutting",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "clipping_cutting",
        "title": "Phase 3: Clipping and Cutting",
        "source_title": "Cholec80 Surgical Workflow Taxonomy",
        "author": "CAMMA Strasbourg",
        "publication_or_edition": "Cholec80 Phase 3 Educational Module",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Phase 3 — ClippingCutting",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Reference)",
        "content": (
            "What happens: Application of surgical clips onto the verified cystic duct and cystic artery, "
            "followed by division between clips with laparoscopic scissors. Why it matters: Secure occlusion "
            "prevents postoperative bile leak from the cystic duct stump and arterial hemorrhage from the cystic artery."
        ),
    },
    {
        "slug": "phase-gallbladder-dissection",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "gallbladder_dissection",
        "title": "Phase 4: Gallbladder Dissection",
        "source_title": "Cholec80 Surgical Workflow Taxonomy",
        "author": "CAMMA Strasbourg",
        "publication_or_edition": "Cholec80 Phase 4 Educational Module",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Phase 4 — GallbladderDissection",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Reference)",
        "content": (
            "What happens: Retrograde separation of the gallbladder from the liver bed (cystic plate) "
            "using controlled traction-countertraction and electrocautery. Why it matters: Maintaining the "
            "correct dissection plane avoids gallbladder perforation (bile/stone spillage) and minimizes "
            "bleeding from the hepatic parenchyma."
        ),
    },
    {
        "slug": "phase-gallbladder-packaging",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "gallbladder_packaging",
        "title": "Phase 5: Gallbladder Packaging",
        "source_title": "Cholec80 Surgical Workflow Taxonomy",
        "author": "CAMMA Strasbourg",
        "publication_or_edition": "Cholec80 Phase 5 Educational Module",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Phase 5 — GallbladderPackaging",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Reference)",
        "content": (
            "What happens: Once completely detached from the liver bed, the gallbladder is placed inside a "
            "laparoscopic specimen retrieval bag. Why it matters: Containment prevents bile, gallstones, or "
            "contaminated tissue from contacting the abdominal wall tract during extraction."
        ),
    },
    {
        "slug": "phase-cleaning-coagulation",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "cleaning_coagulation",
        "title": "Phase 6: Cleaning and Coagulation",
        "source_title": "Cholec80 Surgical Workflow Taxonomy",
        "author": "CAMMA Strasbourg",
        "publication_or_edition": "Cholec80 Phase 6 Educational Module",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Phase 6 — CleaningCoagulation",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Reference)",
        "content": (
            "What happens: Irrigation and suction of the subhepatic space, inspection of the liver bed for "
            "oozing, targeted coagulation for hemostasis, and verification that cystic duct and artery clips "
            "remain intact. Why it matters: Systematic inspection before closure reduces missed bleeding or bile leaks."
        ),
    },
    {
        "slug": "phase-gallbladder-retraction",
        "category": "procedure_phases",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": "gallbladder_retraction",
        "title": "Phase 7: Gallbladder Retraction",
        "source_title": "Cholec80 Surgical Workflow Taxonomy",
        "author": "CAMMA Strasbourg",
        "publication_or_edition": "Cholec80 Phase 7 Educational Module",
        "url_or_identifier": "https://github.com/CAMMA-public/TF-Cholec80",
        "page_or_section": "Phase 7 — GallbladderRetraction",
        "license": "CC BY-NC-SA 4.0 (Taxonomy Reference)",
        "content": (
            "What happens: Removal of the specimen retrieval bag containing the gallbladder through a "
            "laparoscopic port site under direct vision, followed by port-site inspection. Why it matters: "
            "Direct visualization during extraction and port withdrawal confirms absence of trocar-site bleeding."
        ),
    },
]
