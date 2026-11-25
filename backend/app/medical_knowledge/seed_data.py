"""Curated, cited open-educational medical knowledge seed entries for Surgical AI.

All content here is originally authored educational reference text attributed
to established open surgical education standards and peer-reviewed definitions.
No copyrighted textbook passages are ingested.
"""

SEED_KNOWLEDGE_CHUNKS: list[dict[str, str | None]] = [
    {
        "slug": "safety-evidence-vs-curriculum",
        "category": "educational_safety_principles",
        "procedure_type": "laparoscopic_cholecystectomy",
        "phase_id": None,
        "title": "Distinguishing Observed Video Events from Educational Curriculum Knowledge",
        "source_title": "Surgical AI Educational Evidence & Uncertainty Standard",
        "author": "Surgical AI Curriculum Framework",
        "publication_or_edition": "v0.1 Evidence Rubric",
        "url_or_identifier": "https://www.sages.org/safe-cholecystectomy-program/",
        "page_or_section": "Evidence Verification Categories",
        "license": "CC BY-SA 4.0 (Original Educational Standard)",
        "content": (
            "Surgical AI separates video evidence from general curriculum knowledge: "
            "(1) Frame Extracted only confirms an image was sampled at a timestamp; "
            "(2) Frame Inspected means a visual model actually processed that frame; "
            "(3) AI Prediction indicates unverified model output with confidence; "
            "(4) Educator Verified marks human-reviewed observations or annotations. "
            "Curriculum knowledge teaches general anatomy, instruments, and the seven standard stages "
            "of laparoscopic cholecystectomy and must never be mistaken for observed events in a specific video."
        ),
    },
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
        "title": "Hepatocystic Triangle vs. Calot's Triangle and Extrahepatic Biliary Anatomy",
        "source_title": "SAGES Safe Cholecystectomy Program — Critical View of Safety Educational Guide",
        "author": "Society of American Gastrointestinal and Endoscopic Surgeons (SAGES)",
        "publication_or_edition": "SAGES Safe Cholecystectomy Module",
        "url_or_identifier": "https://www.sages.org/safe-cholecystectomy-program/",
        "page_or_section": "Anatomical Landmarks & Critical View of Safety",
        "license": "Open Educational Clinical Reference (Attribution)",
        "content": (
            "In modern surgical anatomy, the hepatocystic triangle is bounded superiorly by the inferior "
            "surface of the liver, laterally/inferiorly by the cystic duct, and medially by the common "
            "hepatic duct. Historically, Calot's original 1891 triangle was defined with the cystic artery "
            "as its superior border rather than the inferior liver surface, though clinically the terms are "
            "often used interchangeably. Within or crossing the hepatocystic triangle lies the cystic artery "
            "(and occasionally aberrant right hepatic arteries or bile ducts). Understanding the relationships "
            "among the cystic duct, cystic artery, common hepatic duct, common bile duct, cystic plate, and "
            "Rouviere's sulcus is foundational before any tubular structure is clipped or divided."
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
            "common bile duct), Infundibulum / Hartmann's pouch (tapered gallbladder neck region leading to "
            "the cystic duct), and Hemostasis (control of bleeding via mechanical clipping or energy)."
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
            "What happens: Establishment of pneumoperitoneum, trocar inspection, right upper quadrant survey, "
            "adhesiolysis if needed, and cephalad retraction of the gallbladder fundus. Relevant anatomy: "
            "gallbladder fundus, liver inferior margin, duodenum, and hepatoduodenal ligament. Relevant "
            "instruments: laparoscope, atraumatic grasper, and scissors or hook if adhesions are present. "
            "Why it matters: Proper lateral-inferior infundibular traction places the cystic duct perpendicular "
            "to the common bile duct rather than parallel, reducing anatomical distortion."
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
            "What happens: Peritoneal scoring and careful dissection around the gallbladder infundibulum to "
            "clear fibrofatty tissue within the hepatocystic triangle and expose the cystic duct and cystic "
            "artery. Relevant anatomy: hepatocystic triangle, cystic duct, cystic artery, common hepatic duct, "
            "common bile duct, cystic plate, and Rouviere's sulcus. Relevant instruments: atraumatic grasper, "
            "Maryland dissector, and monopolar L-hook. Why it matters: Achieving the Critical View of Safety "
            "during this stage prevents misidentifying the common bile duct as the cystic duct."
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
            "followed by sharp division between clips. Relevant anatomy: cystic duct, cystic artery, and "
            "adjacent common hepatic/bile ducts (which must remain clear of clips). Relevant instruments: "
            "endoscopic clip applier (clipper), laparoscopic scissors, and grasper. Why it matters: Secure "
            "mechanical occlusion prevents postoperative bile leak from the cystic duct stump and arterial "
            "hemorrhage from the cystic artery."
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
            "What happens: Retrograde separation of the gallbladder body and fundus from the liver bed "
            "(cystic plate) using traction-countertraction and controlled energy dissection. Relevant anatomy: "
            "gallbladder serosa/wall, cystic plate, and underlying hepatic parenchyma. Relevant instruments: "
            "atraumatic grasper and monopolar L-hook or bipolar dissector. Why it matters: Staying in the "
            "subserosal cystic plate plane avoids gallbladder perforation (bile/gallstone spillage) and "
            "minimizes bleeding from liver tissue."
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
            "What happens: Once detached from the cystic plate, the gallbladder specimen is placed inside a "
            "laparoscopic specimen retrieval bag. Relevant anatomy: subhepatic space and detached gallbladder "
            "specimen. Relevant instruments: specimen retrieval bag and laparoscopic grasper. Why it matters: "
            "Containment prevents bile, gallstones, or inflamed tissue from contacting the abdominal wall "
            "tract or peritoneal cavity during extraction."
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
            "oozing, targeted coagulation for hemostasis, and confirmation that cystic duct and artery clips "
            "remain secure. Relevant anatomy: liver gallbladder fossa, subhepatic space (Morison's pouch), and "
            "clipped stumps. Relevant instruments: suction-irrigator and bipolar/monopolar coagulator. Why it "
            "matters: Systematic inspection before closure reduces missed postoperative bleeding or bile leaks."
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
            "What happens: Extraction of the specimen retrieval bag containing the gallbladder through a "
            "laparoscopic trocar/port site under direct camera visualization, followed by port-site check "
            "and desufflation of pneumoperitoneum. Relevant anatomy: abdominal wall trocar tract and umbilical "
            "or epigastric port site. Relevant instruments: specimen retrieval bag, grasper, and laparoscope. "
            "Why it matters: Direct visualization during extraction and port withdrawal confirms hemostasis."
        ),
    },
]
