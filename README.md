# Lingua Coach

Lingua Coach is a language training web app I'm building one step at a time, mostly to learn how the pieces fit together. The plan is an AI conversation partner, grammar and writing feedback, vocabulary flashcards, and speech and pronunciation practice. It starts with English for non-native speakers and a few European languages.

## Stack

- **Frontend:** React with TypeScript, built with Vite
- **Backend:** Python with FastAPI
- **AI:** a mix of a hosted LLM and open-source models (Whisper for speech, among others)

## Project layout

```
lingua-coach/
├── frontend/   React + TypeScript app (Vite)
├── backend/    FastAPI server
└── .github/    Automation, including the changelog below
```

## Running it locally

You need two terminals, one for each half of the app.

**Backend** (runs on http://127.0.0.1:8000)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
fastapi dev main.py
```

The interactive API docs are at http://127.0.0.1:8000/docs.

**Frontend** (runs on http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

## What works so far

- Flashcards that flip between a word and its meaning, with previous and next buttons
- A backend endpoint, `GET /api/cards`, that returns the word list as JSON

## Changelog

This section fills itself in. Whenever a pull request is merged into `main`, a GitHub Action adds an entry with the date, the PR title, its description, and the list of commits. Newest changes are at the top.

<!-- CHANGELOG:START -->
### 2026-12-31 · Exam practice: type mode with 10/15/no limit and speak mode with Open… ([#20](https://github.com/psarathyp/lingua-coach/pull/20))
Merged by @psarathyp

* AI transcription for the user's input voice

Commits:
- Exam practice: type mode with 10/15/no limit and speak mode with Open…

### 2026-12-31 · Add exam oral section A practice: generated ads, examiner role-play, … ([#19](https://github.com/psarathyp/lingua-coach/pull/19))
Merged by @psarathyp

* Practice conversational skills in exam mode

Commits:
- Add exam oral section A practice: generated ads, examiner role-play, …

### 2026-12-29 · Let learners create conversation scenarios from their own topic ([#18](https://github.com/psarathyp/lingua-coach/pull/18))
Merged by @psarathyp

Commits:
- Let learners create conversation scenarios from their own topic

### 2026-12-29 · Split Conversation into social and work scenarios with formal and fri… ([#17](https://github.com/psarathyp/lingua-coach/pull/17))
Merged by @psarathyp

…end modes; add Learn tab with lessons and exercises

Commits:
- Split Conversation into social and work scenarios with formal and fri…

### 2026-12-29 · Notebook design: Seyès paper, red-pen corrections, divider tabs, acce… ([#16](https://github.com/psarathyp/lingua-coach/pull/16))
Merged by @psarathyp

* notebook design
* French accent bar

Commits:
- Notebook design: Seyès paper, red-pen corrections, divider tabs, acce…

### 2026-12-28 · Add concept-based practice chats with rubric scoring that feeds mastery ([#15](https://github.com/psarathyp/lingua-coach/pull/15))
Merged by @psarathyp

* Adds concept practice to the Conversation tab. GET /api/practice/options suggests the three weakest concepts at or below the learner's writing level. 
* POST /api/practice/chat builds the tutor prompt from the concept, the learner's level and their last five distinct mistakes with it. 
* POST /api/practice/finish grades the learner's messages with a separate call against a 0–4 rubric, with quoted evidence, and records the result as an attempt so it feeds mastery; at least three learner messages are required. 
* No schema change. 8 new tests

Commits:
- Add concept-based practice chats with rubric scoring that feeds mastery

### 2026-12-28 · Add adaptive placement test and move frontend components into a folder ([#14](https://github.com/psarathyp/lingua-coach/pull/14))
Merged by @psarathyp

* Adds an adaptive placement test: two questions per CEFR level (a third breaks a tie), stopping at the first level failed. 
* Questions are written by the LLM from the curriculum with structured output, validated (four distinct options, index 0–3) with one retry. 
* The correct answer stays on the server until the learner answers. Answers are recorded as attempts and feed concept mastery; the result sets all four skill levels. 
* New tables placement test and placement question (migration included), 9 new tests using a fake question writer, and a Placement tab in the frontend. Frontend components moved into src/components/.

Commits:
- Add adaptive placement test and move frontend components into a folder

### 2026-12-28 · Split backend into app package: routers, models, services ([#13](https://github.com/psarathyp/lingua-coach/pull/13))
Merged by @psarathyp

* Refactor only, no behavior change. 
* Splits main.py, models.py, mastery.py and curriculum.py into an app/ package: routers per area (cards, chat, curriculum, learner), models per area behind app.models, services for mastery, curriculum loading, prompts and seeding, plus config, database, deps and llm modules. 
* Verified with an identical OpenAPI schema, alembic check (no changes) and all tests passing

Commits:
- Split backend into app package: routers, models, services

### 2026-12-28 · Add learner profile: levels, attempts, concept mastery, mastery servi… ([#12](https://github.com/psarathyp/lingua-coach/pull/12))
Merged by @psarathyp

* Adds learner, learnerlevel, attempt and conceptmastery tables (with migration). 
* mastery.py updates concept mastery with an exponential moving average (rate 0.3) after each attempt. 
* New endpoints: GET /api/learner and POST /api/attempts. 
* A single default learner is created at startup, behind a get_current_learner dependency that login will replace later. 
* First pytest suite: 9 tests covering the formula and record_attempt with an in-memory SQLite database

Commits:
- Add learner profile: levels, attempts, concept mastery, mastery servi…

### 2026-12-28 · Add curriculum as data: language, concept and example tables loaded f… ([#11](https://github.com/psarathyp/lingua-coach/pull/11))
Merged by @psarathyp

* Adds language, concept and exampleitem tables (Alembic migration included). 
* The curriculum lives in backend/curriculum/.yaml, is validated with Pydantic, and is loaded idempotently at startup by matching language code and concept slug, so concept IDs stay the same across reloads. 
* New endpoints: GET /api/languages, GET /api/languages/{code}/concepts?level=, GET /api/concepts/{id}. Starts with 11 French concepts from A1 to B1.

Commits:
- Add curriculum as data: language, concept and example tables loaded f…

### 2026-12-26 · Add Alembic migrations and review schedule columns on cards ([#10](https://github.com/psarathyp/lingua-coach/pull/10))
Merged by @psarathyp

* Introduces Alembic. 
* The first migration describes the existing card table (existing databases are stamped); the second adds due_at, interval_days, ease and repetitions with server defaults so existing cards are kept. 
* Models move to models.py, create_all is removed, and the backend container runs alembic upgrade head on startup.

Commits:
- Add Alembic migrations and review schedule columns on cards

### 2026-12-26 · Containerization ([#9](https://github.com/psarathyp/lingua-coach/pull/9))
Merged by @psarathyp

* Containerization of all apps - backend, frontend and postgresql

Commits:
- containerization of all apps
- updated sqlite login mode
- Remove macOS-only Rolldown binding from package.json

### 2026-12-24 · Save mistakes as cards ([#8](https://github.com/psarathyp/lingua-coach/pull/8))
Merged by @psarathyp

Commits:
- mistakes as feedback cards
- Lift cards into App: card count on tab, saved state derived from card…

### 2026-12-22 · changes for state retain ([#7](https://github.com/psarathyp/lingua-coach/pull/7))
Merged by @psarathyp

* Moves messages and language state from Chat up to App and passes them down as props, so switching between Flashcards and Conversation no longer clears the chat

Commits:
- changes for state retain

### 2026-12-22 · corrective feedback with llm ([#6](https://github.com/psarathyp/lingua-coach/pull/6))
Merged by @psarathyp

* Adds POST /api/feedback, which uses OpenAI structured output (text_format=Feedback) to return a corrected sentence and a list of mistakes with explanations. 
* The chat checks each user message alongside the tutor request and shows the result under the bubble in a new FeedbackNote component.

Commits:
- corrective feedback with llm

### 2026-12-18 · chat window added ([#5](https://github.com/psarathyp/lingua-coach/pull/5))
Merged by @psarathyp

* Adds a Conversation tab with a chat window. 
* Messages are kept in state and the full history is sent to POST /api/chat on each turn. 
* Includes a language picker, a 'New conversation' button, a typing indicator, auto-scroll, and error messages from the backend.

Commits:
- chat window added

### 2026-12-18 · connect backend and frontend ([#4](https://github.com/psarathyp/lingua-coach/pull/4))
Merged by @psarathyp

* Adds POST /api/chat, which sends the conversation to OpenAI (gpt-5.4-mini) with a tutor system prompt and returns the reply. 
* The API key is read from backend/.env, which is gitignored; .env.example lists the required settings.

Commits:
- connect backend and frontend

### 2026-12-16 · connect front and back ends ([#3](https://github.com/psarathyp/lingua-coach/pull/3))
Merged by @psarathyp

Commits:
- connect front and back ends

### 2026-12-15 · added FastAPI backend ([#2](https://github.com/psarathyp/lingua-coach/pull/2))
Merged by @psarathyp

backend API

Commits:
- added FastAPI backend

### 2026-12-14 · Flashcard feature ([#1](https://github.com/psarathyp/lingua-coach/pull/1))
Merged by @psarathyp

* Initial Flashcards
* Changelog

Commits:
- basic card component added
- change log feature added
<!-- CHANGELOG:END -->
