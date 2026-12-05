# Architecture and Implementation Decisions

- **Phase 0 — `/quiz` route**: Serves `quiz_results.html` at both `/quiz` and `/quiz/{quiz_id}/resultats` until Phase 4 adds the quiz list and question views, so clicking "Quiz" in the top bar opens the Stitch quiz screen directly.
- **Phase 0 — `/plan/imprevu` route**: Opens `/plan` with the incident chat drawer pre-expanded so all 10 Stitch reference screens can be inspected directly via URL, in addition to toggling the drawer from any page via the floating "Un imprévu ?" button.
- **Phase 0 — Top bar student initials**: Computed by helper `compute_initials(student_name)` (first letter of first two words, or first two letters of a single name), defaulting to `"Sara"` (`SA`) across templates until Phase 1 loads the seeded student from SQLite.
- **Phase 1 — Learning tree**: The optional dashboard tree uses persisted progress events: any recorded learning activity shows a growing branch, while a verified event shows a flowering branch. Rest and delay do not alter the tree.
- **Phase 1 — SQLModel minimum**: Require SQLModel 0.0.50 because older versions in the initial range fail to define models with the installed Pydantic 2.12 runtime.
- **Phase 2 — PDF extraction version**: Keep PyMuPDF below 2.0 because the 2.x release pulls extra OCR/runtime dependencies that this prototype does not use.
