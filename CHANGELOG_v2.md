# CHANGELOG — v1 → v2 → v2.1

**Principle:** additive. No v1 module, page, dataset, table, formula or section was deleted. The only edits to existing text are the **corrections and annotations** listed under "Edited in place".

---

## v2.1 — October 26, 2026 (Arogon review fixes)

**Principle:** fix mathematical bugs, remove duplications, add NIAI curriculum integration, and unify retrieval-score definitions across files. **Nothing was deleted.**

### Formula fixes (methodology.md → v2.1)
| Fix | What changed | Why |
|---|---|---|
| **Priority Score zero-product** | `E_strength` → `(0.5 + 0.5 · E_strength)` | Gold Opportunities and technical fixes had Priority = 0 when no competitor evidence existed |
| **Baseline Score bounds** | Added explicit `StructureScore ∈ [0,1]` and `PositionScore ∈ [0.5, 1.0]` definitions | `Score_Base` could exceed 1.0 with unbounded sub-scores |
| **Type C gap threshold** | Added exact rule: `max Sim < 0.65 AND mean Top3 ≥ 0.52`; Type B takes precedence on overlap | Previously undefined; overlapped with Type B |
| **ContentParity multiset** | `|R ∩ D| / |D|` → token multiset (bag-of-words) formula | Unique-set intersection gave false 100% parity on JS-heavy pages |
| **GEO Retrieval Score** | Added §1.5: rank-weighted formula with never-retrieved penalty rank | Page 4 frequency, Page 8 formula box, and methodology text were inconsistent |

### Retrieval score unification (cross-file)
| File | Change |
|---|---|
| `methodology.md` §1.5 | New section with canonical GEO_Score formula |
| `complete_mock_design.md` Page 8 | Formula box rewritten to match §1.5 |
| `complete_mock_design.md` Page 4 | Frequency card corrected (68% → 64% to match example data) |

### Architecture additions (architecture.md → v2.1, merged — nothing removed)
| Addition | Details |
|---|---|
| Repository layout `§3.0` | Canonical `backend/`, `frontend/`, `core/`, `contracts/` layout |
| `contracts/` folder | Shared Pydantic models preventing duplicate schemas between core/ and backend/ |
| `/api/ready` endpoint | Readiness probe (DB + ChromaDB + models); `/api/health` is now liveness-only |
| Overview diagram | Added MCP Server, v2 engines, `busy_timeout`, async calls |
| SQLite `busy_timeout=30000` | Across diagram, stack table, and persistence layer |
| ONNX Runtime + INT8 | Degradation matrix row, tech stack row, graceful degradation tree |
| Memory budget (three-tier) | ~450 MB lite · 4–8 GB full (no local LLM) · 8–16 GB (with local LLM) |
| K-Means / HDBSCAN / UMAP | Tech stack row for NIAI Mod 6 clustering |

### NIAI curriculum alignment (validation_and_evaluation_plan.md → v2.1)
| Section | Content |
|---|---|
| §12 NIAI Module Mapping | Mod 4 (model comparison), Mod 5 (fine-tuning), Mod 6 (clustering), Mod 9 (ONNX quantization) |
| §13 Scope Relief | Automated DOM-mutation for 300 defect fixtures; HC3/RAID for AI-likeness; community Urdu MS MARCO for bootstrap |
| §1 Urdu row | Corrected: MIRACL/mMARCO do **not** include Urdu; ≥100 team-written pairs remain the eval set |

### Open decisions updated
| # | Decision |
|---|---|
| 7 | **Urdu retrieval dataset:** verify HuggingFace `Mavkif/urdu-msmarco-dataset` licence before use |

### JEV (Joint Embedding Vectors) — Full 4-Pillar Integration (v2.1)
| File | Change |
|---|---|
| `methodology.md` §1.3D | Full JEV spec: Pillar 1 (Hierarchical Context Fusion with $v_{JEV}$, $\alpha{=}0.20, \beta{=}0.65, \gamma{=}0.15$), Pillar 2 (Tri-Modal scoring: Dense+Sparse+ColBERT MaxSim, weights 0.40/0.20/0.40), Pillar 3 (Cross-Modal Visual-Text via M18→M4), Pillar 4 (Sub-Span Evidence Highlighting) |
| `methodology.md` §2.2 | Coverage scoring notes JEV mode as optional similarity source |
| `architecture.md` tech stack | Added `BGE-M3 (optional)` row: joint dense-sparse 1024-dim, multilingual EN/UR |
| `project_scope_and_dataset.md` §2.6.2 | Added Features 27 (`jev_colbert_maxsim`) and 28 (`jev_context_drift`) — total features now 28 |
| `validation_and_evaluation_plan.md` §6 | Added JEV/BGE-M3 to Retriever and Embedding model ablation grid levels |
| `feature_register.md` V-16b | Expanded to full JEV RAG Engine scope (4 Pillars, Features 27-28, ONNX INT8, graceful degradation) |
| `core/retrieval/jev_engine.py` | **New file:** Production-ready JEV engine with `JEVRepresentation`, `JEVScoreResult`, and `JointEmbeddingEngine` classes |

---

## New files
| File | Purpose |
|---|---|
| `README.md` | Reading order and map of the document set |
| `docs/v2_modules_spec.md` | Specification of Modules 11–24 and extensions to Modules 1, 2, 5, 6 |
| `docs/feature_register.md` | Single source of truth: every feature with ID, tier, effort, owner, week, status |
| `docs/validation_and_evaluation_plan.md` | Protocol that makes every claim defensible (ground truth, calibration, defect benchmark, ablations, benchmark corpus) |

## Appended sections (original text untouched)
| File | Added |
|---|---|
| `docs/project_overview.md` | Part 2: v2 summary, module map, evidence labels, pages 12–21, v2 scores, disclaimer, team/timeline |
| `docs/project_scope_and_dataset.md` | Part 3: objective, boundaries, new datasets, KPIs, risks, assumptions, ethics; module rows 11–24 inserted in §1.3 table |
| `docs/architecture.md` | §9: diagram, packages, orchestrator, tables, endpoints, budgets, security, degradation, stack |
| `docs/methodology.md` | Part 2: formulas/rules for Modules 11–24 and Unified Score v2 |
| `docs/research_notes.md` | Part 2: research foundations and candidate references (**verify before citing**) |
| `docs/team_plan.md` | v2 plan: 30-day 24/7 schedule, shifts, ownership, module×week, milestones, risks |
| `docs/user_guide.md` | Part 2: pages 12–21, score reading guide, troubleshooting |
| `complete_mock_design.md` | Pages 12–21 wireframes; checklist rows; version 2.0 |
| `seo_layers_comparison.md` | Part 2: re-mapping against 5 layers, 7 pillars, 20-point checklist, cheatsheets, periodic table, plugin skills |

## Edited in place (corrections and annotations only)
| Where | Change | Why |
|---|---|---|
| architecture: diagram, §2.2 text, §8 stack table | "Streamlit" → "React" | React is the chosen framework everywhere else |
| architecture §6.2 | Added note that numbers are estimates, to be measured | Unmeasured claims |
| overview: team table | "Member 2/3" → Iqra Shahzadi / Humaira Sehar; "Streamlit" → "React" | Consistency with `team_plan.md` |
| overview: header | v2 banner | Navigation |
| scope: title | v2 banner | Navigation |
| scope: rows Dashboard, Performance, Memory, Scalability | "→ v2" annotations appended | Scope changed |
| scope: out-of-scope rows (SERP, multi-language, auth, citation monitoring, scheduling, content generation, mobile, page speed) | "→ v2" annotations appended; original wording kept | Scope changed |
| team_plan: header | v2 banner | Dates superseded |
| mock design: footer | Version 1.0 → 2.0 | Versioning |

## Open decisions for the team
1. **One project name** — documents use both *The Bug Slayers* and *The RAG Pack*.
2. **Hardware:** confirm a 16 GB RAM machine for local models (task F-02 measures real numbers).
3. **API keys/providers:** which LLM and search providers the team will actually use (verify current free tiers and terms).
4. **Start date (Day 1)** of the v2 plan.
5. **Ownership split** (proposed in `team_plan.md`).
6. **Phase 2 plan** for authentication, security hardening and project-management process.

## Known limitations of these documents
- Numeric targets (precision, ρ, AUROC, latency) are goals or illustrative examples; the real values come from Module 23 and Week-1 benchmarks.
- API names, free tiers, quotas and terms must be verified when implementing.
- References in `research_notes.md` were written without database access and must be verified.
- Mockup numbers (Pages 12–21) are layout examples, not results.
