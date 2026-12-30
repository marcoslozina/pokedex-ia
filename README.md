# Pokédex IA: FastAPI + React + LLM

> **A Pokémon search with an AI competitive analysis**, built as a self-imposed challenge with an exact contract: FastAPI backend, React frontend, and an LLM behind controlled errors.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-API-412991)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white)
![Vitest](https://img.shields.io/badge/Vitest-6E9F18?logo=vitest&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED?logo=docker&logoColor=white)

### At a glance

| | |
|---|---|
| **What** | Search a Pokémon (PokeAPI data, reshaped by the backend) and ask an LLM for a competitive analysis |
| **LLM features** | Plain analysis, streaming over SSE, and structured output (typed JSON with Pydantic) |
| **Resilience** | TTL cache, rate limiting (5 per minute per IP), and a controlled 502 when the LLM fails, never a 500 |
| **Security** | The LLM key lives only in the backend; a Pokémon 404 stops before any LLM call |
| **Tested** | 19 backend tests (pytest + respx, no real network) and 11 frontend tests (Vitest + RTL); ruff and oxlint clean |
| **Scope** | Every required and every optional item of the [statement](ENUNCIADO.md) |

## Quick start

```bash
cp backend/env.example backend/.env    # add OPENAI_API_KEY to try the AI analysis
docker compose up --build              # frontend http://localhost:5173, API http://localhost:8000
```

Without a key, everything works except the AI analysis, which answers a controlled 502.

```bash
curl -s localhost:8000/pokemon/pikachu
```

Run without Docker, or run the tests: see [Running it](#running-it).

## Architecture

```
Frontend (React+Vite, :5173)  --->  Backend (FastAPI, :8000)  --->  PokeAPI (public)
     browser fetch                   proxy + reshape + cache          data source
     to localhost:8000                       |
                                              v
                                        OpenAI API (LLM)
                                     competitive analysis
```

The frontend calls the backend directly from the browser (`localhost:8000`, hardcoded, with CORS
enabled). The backend is the only one that talks to PokeAPI and OpenAI — the LLM API key never
leaves the backend.

## Running it

### Option A — local, two terminals

```bash
# terminal 1
cd backend
cp env.example .env    # fill in OPENAI_API_KEY
uv sync
uv run uvicorn app.main:app --reload   # http://localhost:8000

# terminal 2
cd frontend
npm install
npm run dev             # http://localhost:5173
```

### Option B — Docker Compose

```bash
cp backend/env.example backend/.env   # fill in OPENAI_API_KEY (optional, see below)
docker compose up --build
```

Without a real `OPENAI_API_KEY`, everything works except `POST /pokemon/{name}/analysis`, which
returns a controlled 502 instead of generating an analysis — never a 500 or a crash. Verified
during this same development: see `backend/README.md`, section "Decisiones de diseño".

## Documents

The rest of the documentation is in Spanish; this README is the English entry point.

- [`ENUNCIADO.md`](./ENUNCIADO.md): the full contract, with endpoints, JSON schemas and technical requirements.
- [`PROMPTS_DESARROLLO_INCREMENTAL.md`](./PROMPTS_DESARROLLO_INCREMENTAL.md): the phase-by-phase prompts used to build it.
- [`backend/README.md`](./backend/README.md): endpoints, design decisions, backend structure.
- [`frontend/README.md`](./frontend/README.md): components, hooks, frontend design decisions.

## What is implemented

| Item | Status |
|---|---|
| Backend — `GET /pokemon/{name}` (fetch PokeAPI, reshape, controlled 404) | Done (required) |
| Backend — `POST /pokemon/{name}/analysis` (LLM integration, controlled errors) | Done (required) |
| Backend — layered architecture (routers/services/schemas/core) | Done (required) |
| Backend — pytest tests + respx (network) + LLM mock, never touching the real internet | Done (required) — 19/19 passing |
| Frontend — search with debounce + data table/card | Done (required) |
| Frontend — functional hooks (`usePokemon`, `useAnalysis`, custom debounce hook) | Done (required) |
| Frontend — separate AI analysis button, with its own loading state | Done (required) |
| Frontend — Vitest + RTL tests mocking `fetch` | Done (required) — 11/11 passing |
| Backend — in-memory TTL cache for `GET /pokemon/{name}` | Done (optional) |
| Frontend — `AbortController` (avoids request races in the search) | Done (optional) |
| Frontend — history of the last 5 searches (`localStorage`) | Done (optional) |
| Docker Compose (backend + frontend) | Done (optional) — build and runtime verified; a real bug was found and fixed (`uv run` without `--no-sync` downloaded dev dependencies on every container start, see `backend/README.md`) |
| Backend — lint (`ruff`) | Done — 0 findings |
| Frontend — lint (`oxlint`) | Done — 0 warnings (2 original ones resolved: one refactored, one documented with `oxlint-disable` + reason, see `frontend/README.md`) |
| Streaming (SSE) of the AI analysis | Done (optional) — `POST /pokemon/{name}/analysis/stream`, verified with tests (pre-flight vs mid-stream error) and in a browser; seeing the real text appear word by word is still missing, that needs your `OPENAI_API_KEY` |
| Rate limiting on `/analysis` and `/analysis/stream` | Done (optional) — 5 per 60s per IP, shared between both endpoints, verified with tests and live (curl) |
| Structured LLM output (typed JSON instead of free text) | Done (optional) — `POST /pokemon/{name}/analysis/structured` with `client.chat.completions.parse` + Pydantic, separate button in the frontend, verified with tests and in a browser |

## Final checklist (self-assessment, same criteria as `fullstack-js-challenge/`)

- [x] `uv sync && uv run uvicorn app.main:app` starts the backend with nothing else to do
      besides copying `.env`.
- [x] `uv run pytest` runs and passes (19/19) without depending on the internet or a real API key.
- [x] `npm install && npm run dev` starts the frontend and shows real PokeAPI data.
- [x] `npm run test` runs and passes (11/11) mocking `fetch`.
- [x] `uv run ruff check .` and `npm run lint` run clean (0 findings).
- [x] The JSON of `/pokemon/{name}` matches the contract in `ENUNCIADO.md` exactly.
- [x] `docker compose up --build` starts both services and they respond (verified).
- [x] The LLM API key never reaches the frontend — it lives only in `backend/.env`
      (git-ignored).
- [x] A Pokémon 404 on `/analysis` stops BEFORE calling the LLM (dedicated test:
      `test_post_analysis_pokemon_not_found_never_calls_llm`).

- [x] Verified in a real browser (Chrome, via claude-in-chrome): searching for "pikachu"
      renders the full card, sprite, types, stats and abilities. A real CSS bug showed up
      there (compressed layout from a bad interaction between `margin: auto` and the Vite
      `#root` flexbox) — see "Decisiones de diseño" in `frontend/README.md` for the detail.
      Already fixed and re-verified.
- [x] The "Generar análisis IA" button tested in a browser without `OPENAI_API_KEY`: it shows
      the backend's controlled error on screen, it neither crashes nor hangs.

- [x] 404 verified in a browser: searching for a non-existent name shows "No existe ese
      Pokémon." right away, without breaking the next search (tested by chaining an invalid
      search → a valid one, with no leftovers from the previous state on screen).
- [x] TTL cache verified with real evidence (not just the test): the first `GET
      /pokemon/charizard` took 0.15s (a real trip to PokeAPI), the second and third
      0.0007-0.0009s — ~200x faster, cache hit confirmed against the really running server.
- [ ] `AbortController` (request race) — verified only by the unit test with a hand-controlled
      promise (`PokemonCard.test.tsx`), not manually in a browser. This is intentional: our
      backend answers in <1ms with the cache, so deliberately winning the race by typing fast
      is not reliably reproducible by hand — a test with controlled promises is the right tool
      for this, not clicking fast.

Pending: try the LLM happy path with a real `OPENAI_API_KEY` loaded in `backend/.env` — that
code was never executed against the real provider, only the error path (without a key).

## Tech stack

| Area | Tools |
|---|---|
| Backend | Python 3.11+, FastAPI, httpx, Pydantic, OpenAI SDK, uv |
| Frontend | React, TypeScript, Vite |
| Tests | pytest, respx, Vitest, React Testing Library |
| Quality | ruff, oxlint |
| Run | Docker Compose |

## License

MIT. See [LICENSE](LICENSE).
