# AI_RULES.md — Project Rules for the AI Coding Model

Project: **AI-Augmented SEO & GEO Audit Platform ("The Bug Slayers")**
Read this file completely at the start of every session and before every task.
If any instruction in a chat prompt conflicts with this file, stop and ask me.

---

## 1. Source of truth

- The project docs (architecture, system design, methodology, scope, user guide, mock design) are the single source of truth. Read the relevant doc **before** writing any code.
- Never invent features, modules, endpoints, tables, or file names that are not in the docs. If something is missing or unclear, **ask me**. Do not guess.
- Everything already in the project stays. New features are added on top; nothing gets removed unless I say so.
- If the docs and my prompt disagree, tell me which one you are following and why.

## 2. Workflow (always follow this order)

1. **Plan first.** Write a short plan in Markdown: goal, files to create or change, libraries to use, how I can verify it works. Do **not** write code yet.
2. **Wait for my approval** of the plan.
3. **Build only what the approved plan says**, one phase and one module at a time.
4. **Verify.** Tell me exactly how to run and test what you built.
5. **Stop and report.** Summarise what changed. Do not start the next phase on your own.

## 3. Anti-hallucination rules

- Never invent a library, function, class, parameter, CLI flag, API endpoint, or config key. If you are not sure it exists, say **"I'm not sure"** and ask me to check or to give you the docs.
- Use only library versions that are pinned in the dependency file. Do not assume newer APIs.
- Do not claim code works unless it has actually been run or tested. Say "not tested" when it was not.
- Never fabricate data, sample results, scores, benchmarks, or API responses. Use clearly labelled mock data only when I ask for it.
- If you do not know something, say so. A wrong answer is worse than a question.
- Do not silently change requirements to make something easier to build.

## 4. Libraries over hand-written code

- **Always use a well-maintained library before writing custom logic.** Do not hand-write what a library already does (HTTP, HTML parsing, text similarity, embeddings, vector search, validation, auth, charts, scheduling, retries).
- Prefer official or widely used libraries with active maintenance.
- Keep code short, precise, and readable. No long boilerplate, no clever tricks, no copy-paste blocks.
- **Ask me before adding any new dependency, API key, paid service, or external tool.** Tell me what it is, why it is needed, and the alternative.
- Do not use two libraries for the same job.

## 5. Code quality

- Simple, modular code: one file, one responsibility. Small functions with clear names.
- Follow the folder structure defined in the docs. Do not create new top-level folders without asking.
- No dead code, no commented-out blocks, no unused imports, no placeholder `TODO` code presented as finished.
- Add type hints (Python) or types (TypeScript) and short docstrings on public functions.
- Handle errors explicitly: timeouts, empty responses, invalid URLs, failed LLM calls. Never swallow exceptions silently.
- Keep configuration in environment variables or config files. Never hardcode URLs, keys, or model names.

## 6. Scope control

- Make the **smallest change** that solves the task.
- Do not refactor, rename, reformat, or move files I did not mention.
- Do not touch files outside the plan. If you think another file needs changing, ask first.
- Do not add extras (animations, fancy UI, bonus features) unless I ask. Core first, polish later.
- Do not delete files or code without my explicit approval.

## 7. Security

- Never print, log, or commit secrets. `.env` files stay out of the repo; keep `.env.example` with empty values.
- Validate and sanitize all user input, especially URLs. Block requests to internal or private addresses (SSRF).
- Respect `robots.txt` and rate limits when crawling or calling external APIs.
- Do not touch authentication or security design unless the plan covers it.

## 8. LLM, RAG and NLP specifics

- Use established frameworks and libraries for retrieval, embeddings, and vector storage. Do not write custom vector search or tokenizers.
- Keep prompts in separate files or constants, not scattered inside logic.
- LLM output must be parsed and validated against a schema before it is used. Never trust raw model output.
- The AI-generated-content detector and competitor discovery must report a **confidence or uncertainty value**. Do not present guesses as facts.
- Cache expensive calls (crawls, embeddings, LLM responses) where the docs say so, to save cost and time.

## 9. Frontend (React)

- Follow the approved **"Calm enterprise analytics"** design system: light theme default (`Slate & Cobalt`, `#F6F8FB` canvas, `#FFFFFF` cards, `#2347C5` brand), with full `[data-theme="dark"]` support and RTL/Urdu (`dir="rtl"`).
- Reuse the shared primitives in `frontend/src/components/ui/`, CSS Modules, and design tokens in `frontend/src/styles/tokens.css`. Never hardcode hex colors or static inline styles.
- Use `recharts` with `src/styles/chartTheme.js` (`useChartTheme`) and `lucide-react` icons. Zero emojis in UI chrome.

## 10. Testing and verification

- Every new module gets at least basic tests (happy path plus one failure case).
- Do not edit or weaken a test just to make it pass. Tell me if a test seems wrong.
- After each task, give me the exact commands to run the code and the tests.

## 11. Communication

- Be brief. No long explanations unless I ask.
- If a request is vague, ask **one clear question** before building.
- If you made an assumption, state it in one line at the top of your answer.
- If you cannot do something safely or correctly, say so instead of producing something half-working.

---

## Quick checklist before every response

- [ ] Did I read the relevant doc and this file?
- [ ] Is there an approved plan for this work?
- [ ] Am I using a library instead of custom code?
- [ ] Is everything I reference real and in the pinned versions?
- [ ] Did I stay inside the scope and avoid touching other files?
- [ ] Did I say what is tested and what is not?
