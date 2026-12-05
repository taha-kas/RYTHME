# RYTHME — Build spec for Antigravity

Put this file at the repo root as `SPEC.md`. Put the 10 Stitch HTML files in `stitch_reference/` and the two logo files in `assets/`. Read this whole file before writing any code, then work phase by phase (section 12).

## 0. How to work

- Work in the phases of section 12. At the end of each phase: run the app, list what works, commit with git, and STOP. Wait for my go before the next phase.
- Quota is limited. Write whole files in one go. Do not refactor finished code. Do not run browser automation or screenshots unless I ask. Tests only for `rest_rules.py` and `planner.py`.
- Do not add features that are not in this spec. Do not invent colors, fonts, emojis or marketing copy. No lorem ipsum.
- All UI text is in French. Code, comments, identifiers and commit messages are in English.
- If something is ambiguous, pick the simplest option, write one line in `DECISIONS.md`, and continue.

## 1. Product

RYTHME is a study-planning platform for university students (first target: 2nd-year Big Data at ENSA Berrechid). Agents analyse the student's courses, schedule, commute and the job market, then produce a realistic plan that includes independent study for modules that arrive too late in the curriculum (example: Python is only taught in semester 2). Principle: the AI proposes, the student always decides. Sleep and rest rules cannot be violated by any plan. This is a hackathon prototype: it must run on one laptop, and the demo path (section 11) must be flawless.

## 2. Stack and layout

- Backend: Python 3.11+, FastAPI, SQLModel + SQLite, Jinja2 templates, Pydantic v2, `python-dotenv`. One process: `uvicorn app.main:app --reload`.
- Frontend: server-rendered Jinja2 pages, Tailwind via CDN (same as the Stitch files), vanilla JS modules in `static/js/`, no Node build step. Material Symbols Outlined icons and Google Fonts as in the Stitch files.
- Code editor in the project page: Monaco from a CDN.
- LLM layer: provider interface with a mock provider (default) and an OpenAI provider (section 6).

```
rythme/
  app/
    main.py  config.py  db.py  models.py  deps.py
    routers/    auth.py onboarding.py plan.py courses.py quiz.py projects.py internships.py chat.py admin.py
    services/   planner.py rest_rules.py progress.py runner.py pricing.py jobs.py
    agents/     provider.py mock_provider.py openai_provider.py tools.py schemas.py prompts/*.md
    templates/  base.html partials/ pages/
    static/     js/ css/app.css img/ tailwind.config.js
  fixtures/     seed.json agent_outputs/*.json courses/*.md market_snapshot.json
  stitch_reference/  (the 10 Stitch HTML files, never edited)
  assets/       rythme-logo-bleu.png rythme-logo-blan.png
  tests/        test_rest_rules.py test_planner.py
  SPEC.md DECISIONS.md README.md .env.example
```

## 3. Design reference (Stitch files)

The 10 files in `stitch_reference/` are the visual source of truth. Facts about them:

- All 10 share one identical Tailwind config (colors, spacing, font sizes, radius). Extract it once into `static/tailwind.config.js` and load it from `base.html`. Tokens: navy `#14203F`, cream `#FAF7F2`, ink `#181818`, amber `#F4A300`, success `#17724A`, error `#C62F2F`, indigo `#4B4FB8`, plus `navy-8/16/32/56`, `amber-25`, `indigo-15`. Fonts: Archivo Black (wordmark), Poppins 600 (titles), Lexend Deca (everything else).
- Layout: navy top bar 76 px high, content max width 1120 px, flat white cards with a 1 px border, 8 px radius, no shadows, no gradients.
- The logo is embedded as a huge base64 image in each file. Do NOT copy that. Crop the transparent padding of the two PNGs in `assets/` with Pillow (use the alpha-channel bounding box) and save `static/img/logo-navy.png` and `static/img/logo-cream.png`.
- Stitch pages use hash links (`#plan`). Replace them with real routes (section 4).
- The Stitch pages contain small scripts keyed on data attributes: `data-plan-view`, `data-option-card`, `data-toggle-group`, `data-course-tab`, `data-save-offer`, `data-reading-copy`, `#add-module-btn`. Keep those hooks and move the logic to `static/js/`.

Rules: reproduce the Stitch markup as closely as possible when turning each file into a template. Only replace hard-coded content with template variables or JS-rendered data. Do not redesign. Create a `base.html` (head, fonts, Tailwind config, top bar, floating button "Un imprévu ?") and partials for repeated parts (top bar, signup stepper, progress bar, module card). Compute the initials in the top bar from the student's name. Mark the active nav link from the current route.

Screens that do not exist in Stitch must be built from the same tokens and components, in the same style: sign-up steps 1, 2, 4, 5; the "analysis in progress" screen; quiz list and quiz question; login. Keep them minimal.

## 4. Routes and pages

| Route | Template source | Notes |
|---|---|---|
| `/connexion` | new | Email + password, plain. Demo shortcut: "Entrer en mode démo" |
| `/inscription/1` to `/inscription/5` | `inscription_documents_3_5.html` | Step 3 is the Stitch file. Steps: Identité, Formation, Documents, Disponibilités, Confirmation |
| `/analyse` | new | Progress list that polls `/api/jobs/{id}` every 2 s; the student can leave and come back |
| `/diagnostic` | `diagnostic_de_ta_formation.html` | Rows come from the diagnostic proposal; toggles Garder / Modifier; "Valider le diagnostic" |
| `/tableau-de-bord` | `tableau_de_bord.html` | Today's slots, pending proposals, continue-learning row |
| `/plan` | `plan.html` | Week grid from `plan_events`; views Semaine / Mois / Liste; export `.ics` |
| chat drawer | `plan_un_impr_vu.html` | Available on every page via the floating button |
| `/cours` | `cours.html` | Tabs "Ce semestre" / "Autoformation" |
| `/cours/{module_id}/chapitre/{n}` | `cours_python_pour_la_data_chapitre_3.html` | Markdown rendered; exercises panel; "Écouter" button; A- / A+ |
| `/quiz`, `/quiz/{id}`, `/quiz/{id}/resultats` | `quiz_r_sultats.html` (+ new list, question) | Results screen has "Générer des exercices ciblés" |
| `/stages` | `stages.html` | Offers from the cached market snapshot |
| `/projets`, `/projets/{id}` | `projets_analyse_de_donn_es.html` | Monaco editor, file tree, run button, milestones, mentor input |
| `/admin/couts` | new, plain table | Token usage and estimated cost (section 10) |

## 5. Data model (SQLModel)

`Student` (name, email, password_hash, program, school, commute_mode, commute_minutes, extracurricular json, internship_need json, availability json) · `Document` (kind: schedule | curriculum | course, path, status, extracted json) · `Module` (name, semester, origin: school | self_study, priority, progress) · `Chapter` (module_id, n, title, markdown, status) · `Exercise` (chapter_id, prompt, topic, status) · `Quiz` / `QuizAttempt` (score, answers json, weak_topics json) · `PlanEvent` (type: school | self_study | review | project | commute | rest, title, start, end, module_id, status, plan_version) · `PlanVersion` · `Proposal` (kind: diagnostic | plan | incident | verification, payload json, status: pending | accepted | modified | refused, created_at) · `ProgressEvent` (module_id, chapter_id, source: detected | declared | verified, confidence, note) · `Incident` (date, type, level, chosen_option) — never store free text about health · `Project` (title, goal, dependencies json, milestones json, deadline, status) · `ProjectFile` · `MarketSnapshot` (program, week, skills json, offers json) · `Job` (kind, status, steps json) · `UsageLog` (provider, model, input_tokens, output_tokens, cost_usd, purpose).

## 6. Agent layer

Interface `AgentProvider` in `agents/provider.py`:

```
run_task(task: str, student_context: dict, tools: ToolRegistry) -> TaskResult
chat(student_id: int, message: str, tools: ToolRegistry) -> ChatResult
```

Tasks: `extract_documents`, `analyse_market`, `build_diagnostic`, `generate_course`, `generate_exercises`, `grade_quiz`, `classify_incident`, `propose_incident_options`, `mentor_hint`, `verify_progress`. Every output is validated against a Pydantic schema in `agents/schemas.py`. Invalid output: retry once, then fall back to the mock output and log it.

- **MockProvider** (default, `LLM_PROVIDER=mock`): returns JSON from `fixtures/agent_outputs/`, parameterised by student data where cheap (names, dates, module list). Streams chat answers word by word with a short delay so the demo looks live. The whole app must work with no API key.
- **OpenAIProvider** (`LLM_PROVIDER=openai`): implement in the last phase. Use the OpenAI Agents API: one durable session per student (store `session_id` on `Student`), one main agent, function tools implemented in `agents/tools.py`, `multi_agent` enabled only for the market-analysis task, web search tool for the market. BEFORE writing it, fetch the current official docs at `developers.openai.com/api/docs/guides/agents-api` and confirm method names and field names (the product is in beta and names change). If the Agents API is not available with our key, fall back to the Responses API with Structured Outputs behind the same interface. Model names come from env vars `MODEL_LIGHT`, `MODEL_MID`, `MODEL_STRONG`; verify the slugs against the account's model list. Routing: light for extraction and quizzes, mid for planning, chat and mentor, strong only for the diagnostic. Keep the student profile and course text at the start of each request so prompt caching applies.
- **Function tools** exposed to the main agent (plain Python functions, no LLM inside): `get_schedule`, `get_today_plan`, `get_deadlines`, `get_student_results`, `check_rest_rules(plan)`, `save_progress_event`, `create_proposal(kind, payload)`. Sub-agents cannot use function tools, so any task that needs them stays in the main agent.
- **Human validation without blocking**: an agent never applies a plan change. It calls `create_proposal`; the run ends; the UI shows the proposal; only the student's click applies it (`accepted`, `modified`, `refused`) and the decision is appended to the session as a message.
- **Event-driven, not a loop**: jobs run through FastAPI `BackgroundTasks` and update a `Job` row. Triggers: onboarding finished, diagnostic validated, plan validated, quiz submitted, chat message, progress declared, project milestone reached, and a "replan" endpoint called once a day.

## 7. Core flows

1. **Onboarding**: 5-step wizard, progress saved at each step. Uploaded files (PDF, Word, image) are stored; PDF text via PyMuPDF; images go to the mock or the vision model. After step 5, show the extracted schedule and modules for confirmation, then start the analysis job.
2. **Analysis job** (steps shown on `/analyse`): read courses, analyse the market (shared `MarketSnapshot` per program and week, reused for all students), analyse schedule and commute, prepare the diagnostic.
3. **Diagnostic**: modules classified as `à rattraper en autoformation`, `utiles maintenant`, `effort allégé`, each with a reason and sources. Rule: the agent never recommends skipping a school module or exam; it can only reduce the recommended time. A module is "late" when the market asks for it and it is scheduled later than the student's current semester.
4. **Plan generation** (`services/planner.py`, deterministic Python): inputs are fixed school events, commute, extracurricular, availability, self-study hours per module, project deadlines. It fills free slots between 08:00 and 21:00 with self-study, review and project blocks, puts self-study for late modules ahead of their school semester, and returns a proposal. The LLM chooses priorities and wording; code places the blocks.
5. **Rest rules** (`services/rest_rules.py`, configurable constants): sleep window 23:00 to 07:00, hard floor 6 h of sleep (a plan below it is rejected and recomputed), target 7 to 9 h, one full rest day per week (Sunday by default), a break of at least 15 min after each 2 h block. `check_rest_rules` runs on every plan and every incident option before it is shown.
6. **Incident chat** (drawer from `plan_un_impr_vu.html`): free text goes to the model; classify into type (fatigue, maladie, urgence, trajet, autre) and level (léger, moyen, fort). Persist only type, level and date, never the text. Ask one clarifying question when the message is vague. If the message suggests serious distress, do not replan: answer kindly and point to a trusted person or a health professional. Otherwise produce exactly three options plus "Autre chose" and "Garder mon plan": A journée allégée (review only), B reporter (shows the extra load on following days), C repos complet (catch-up spread over later days). Each option shows its consequence, computed by the planner and checked by the rest rules. On choice, apply the diff to `plan_events` and refresh the calendar.
7. **Progress events** with a source and a confidence: `detected` (platform saw it), `declared` (student said so in chat), `verified` (passed a 3 to 5 question mini-quiz). A declared progress triggers a short mini-quiz proposal that the student may refuse.
8. **Quizzes**: submitting a quiz stores answers and weak topics. The results page lists "Sujets à revoir" and the button "Générer des exercices ciblés" creates new `Exercise` rows on those topics.
9. **Projects**: a project has a sheet (goal, milestones, dependencies, deadline) proposed by the agent and validated by the student. The student edits files in Monaco and runs `main.py` through `services/runner.py`: temp directory, `subprocess` with a 10 s timeout, matplotlib Agg backend, output and generated PNG returned. Demo-only isolation: say so in `README.md`. NumPy, Pandas and Matplotlib must be installed in the app environment (`requirements.txt`). Milestones are checked by simple rules (file exists, output contains X); a reached milestone creates a progress event. If milestones fall behind the deadline, create a replan proposal that drops the lowest-priority blocks.
10. **Stages**: show offers from `MarketSnapshot` filtered by the student's criteria, with a compatibility percentage computed from the student's planned skills. Show a line "Offres issues de recherches web. Vérifie sur le site d'origine." Saving an offer toggles in the database.

## 8. Privacy and safety

- Health information: only type and level, never details. The chat text is not stored in the database.
- No medical advice anywhere. Serious distress gets the kind answer described in 7.6.
- Every proposal states what changes and why; nothing changes without a click.
- Passwords hashed. Secrets only in `.env`, never committed.

## 9. Accessibility

Keep the ARIA attributes, focus rings and `aria-pressed` states from the Stitch files. Add: a text-size control that persists, an "Accessibilité" panel (top bar button) with a dyslexia-friendly font toggle (OpenDyslexic from a CDN) and increased line spacing, an "Écouter" button using the browser `speechSynthesis` API on course text, and a "Liste" view of the plan that is fully keyboard and screen-reader friendly. Never rely on color alone for status; keep the icon or word next to it.

## 10. Cost log

Wrap every provider call: record input and output tokens (the API returns them), model, purpose, and an estimated cost from a price table in `config.py` (editable per model, USD per million tokens). `/admin/couts` shows totals by purpose and an estimated cost per student per month. Mock calls log zero.

## 11. Seed data and demo path

- `fixtures/seed.json`: one demo student using the sample data visible in the Stitch pages (name, modules, schedule, courses, offers, quiz). Fixed "now": `DEMO_NOW=2026-12-05T09:30` (a Saturday) in `.env`. A button on `/admin` resets the demo.
- Demo path to keep flawless: (1) sign-up step 3 with documents → (2) analysis → (3) diagnostic showing Python as late → validate → (4) plan with self-study before semester 2 → validate → (5) Saturday message "Je me suis réveillé malade, je ne peux pas travailler aujourd'hui" → three options → choose A → calendar updates → (6) quiz results with "Générer des exercices ciblés". Optional: project page with a run.

## 12. Phases (stop after each)

0. **Scaffold**: repo layout, `base.html`, Tailwind config extraction, logo crops, nav partial, all 10 Stitch pages served as templates with their static content and real routes. Done when every nav link opens the right page with the right look.
1. **Data and seed**: models, SQLite, seed loader, login (demo shortcut), pages read real data (dashboard, courses list, course reading, quiz results, stages) from the database.
2. **Onboarding to plan**: wizard, upload, analysis job with `/analyse`, diagnostic page and validation, deterministic planner with rest rules and tests, plan page from `plan_events`, proposal validation. Mock provider only.
3. **Incident chat**: drawer on all pages, classification, three options with consequences, apply, calendar refresh, minimal health storage, vague-message and distress handling.
4. **Courses, quizzes, progress**: quiz flow and weak topics, targeted exercises, declared progress and mini-quiz, progress events, "Écouter" and text size, accessibility panel.
5. **Projects and internships**: Monaco, file tree, runner, milestones, mentor hint, replan proposal on delay; stages page with save toggle.
6. **Real agents and polish**: `OpenAIProvider` (read the docs first), model routing, usage log and `/admin/couts`, `README.md` with run steps and known limits, demo reset, final pass on the demo path.

## 13. Do not

No React or other build tooling. No new colors, icons sets, fonts or emojis. No extra pages or features. No storing of health details. No blocking agent runs that wait for a click. No claim in the UI that something is verified when it is not.
