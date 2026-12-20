# M0 — Requirements
Deadline: 2026-12-19. Internal target: 2026-12-18 20:00 MSK (proposed).
Sources: case specification pp. 1–5; customer slides 5–9.

| ID | Requirement | Acceptance |
|---|---|---|
| FR-01–03 | Load, chunk, index corpus | Valid documents processed; source locators preserved; errors reported |
| FR-04–06 | Retrieval, grounded answer, citations | Relevant chunks returned; claims supported by exact fragments |
| FR-07 | Abstention | Unsupported questions refused |
| FR-08–09 | External adapter and fallback | Live API test and simulated failure; local mode survives |
| FR-10 | API or UI | Question can be submitted and answer inspected |
| FR-11 | Transfer | New corpus indexed with unchanged core |
| FR-12–13 | Lexical baseline and evaluation | Same evaluation set; metrics and comparison exported |
| FR-14 | Document error report | Failed files listed with reasons |
| NFR-01–07 | Reproducibility, confidentiality, secrets, data/instruction separation, freeze, paraphrases/repeats, errors | Clean launch; no local documents sent to external knowledge source; no secrets in Git; frozen code/models/prompts/thresholds; robustness tests |
| NFR-08 | CPU Colab (team constraint) | End-to-end smoke test on CPU |

Deliverables: runnable prototype, external adapter, transfer evidence, frozen Git version, README, evaluation script, comparison table, 5–10 error cases, 10–15 slides, both participants at defense.
