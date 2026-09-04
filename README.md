# Pokédex IA — FastAPI + React + LLM Challenge

Challenge auto-impuesto para entrenar dominio de **FastAPI (Python) + React +
integración con un LLM**, en el mismo formato que otro challenge personal resuelto en
Node/Express/React (`fullstack-js-challenge`, en un repo aparte): un enunciado con
contrato exacto, resuelto en fases documentadas.

**Estado: implementado — TODOS los requisitos obligatorios y TODOS los opcionales del
enunciado (cache TTL, historial, Docker, streaming, rate limiting, structured output),
lint limpio en ambos lados.**

- [`ENUNCIADO.md`](./ENUNCIADO.md) — el contrato completo: endpoints, schemas JSON,
  requisitos técnicos.
- [`PROMPTS_DESARROLLO_INCREMENTAL.md`](./PROMPTS_DESARROLLO_INCREMENTAL.md) — la
  secuencia de prompts fase por fase que se usó para construirlo.
- [`backend/README.md`](./backend/README.md) — endpoints, decisiones de diseño,
  estructura del backend.
- [`frontend/README.md`](./frontend/README.md) — componentes, hooks, decisiones de
  diseño del frontend.

## Arquitectura

```
Frontend (React+Vite, :5173)  --->  Backend (FastAPI, :8000)  --->  PokeAPI (pública)
     browser fetch                   proxy + reshape + cache          fuente de datos
     a localhost:8000                        |
                                              v
                                        OpenAI API (LLM)
                                     análisis competitivo
```

El frontend le pega al backend directamente desde el navegador (`localhost:8000`,
hardcodeado con CORS habilitado). El backend es el único que habla con PokeAPI y con
OpenAI — la API key del LLM nunca sale del backend.

## Correrlo

### Opción A — local, dos terminales

```bash
# terminal 1
cd backend
cp env.example .env    # completá OPENAI_API_KEY
uv sync
uv run uvicorn app.main:app --reload   # http://localhost:8000

# terminal 2
cd frontend
npm install
npm run dev             # http://localhost:5173
```

### Opción B — Docker Compose

```bash
cp backend/env.example backend/.env   # completá OPENAI_API_KEY (opcional, ver abajo)
docker compose up --build
```

Sin `OPENAI_API_KEY` real, todo funciona igual salvo `POST /pokemon/{name}/analysis`,
que responde un 502 controlado en vez de generar un análisis — nunca un 500 ni un
crash. Verificado en este mismo desarrollo: ver `backend/README.md`, sección
"Decisiones de diseño".

## Qué está implementado

| Item | Estado |
|---|---|
| Backend — `GET /pokemon/{name}` (fetch PokeAPI, reshape, 404 controlado) | Hecho (obligatorio) |
| Backend — `POST /pokemon/{name}/analysis` (integración LLM, errores controlados) | Hecho (obligatorio) |
| Backend — arquitectura en capas (routers/services/schemas/core) | Hecho (obligatorio) |
| Backend — tests pytest + respx (red) + mock del LLM, sin tocar internet real | Hecho (obligatorio) — 19/19 passing |
| Frontend — búsqueda con debounce + tabla/card de datos | Hecho (obligatorio) |
| Frontend — hooks funcionales (`usePokemon`, `useAnalysis`, custom hook de debounce) | Hecho (obligatorio) |
| Frontend — botón de análisis IA separado, con su propio loading | Hecho (obligatorio) |
| Frontend — tests Vitest + RTL mockeando `fetch` | Hecho (obligatorio) — 11/11 passing |
| Backend — cache TTL en memoria para `GET /pokemon/{name}` | Hecho (opcional) |
| Frontend — `AbortController` (evita carrera de requests en la búsqueda) | Hecho (opcional) |
| Frontend — historial de últimas 5 búsquedas (`localStorage`) | Hecho (opcional) |
| Docker Compose (backend + frontend) | Hecho (opcional) — build y runtime verificados; se encontró y arregló un bug real (`uv run` sin `--no-sync` bajaba deps de dev en cada arranque del contenedor, ver `backend/README.md`) |
| Backend — lint (`ruff`) | Hecho — 0 findings |
| Frontend — lint (`oxlint`) | Hecho — 0 warnings (2 originales resueltos: uno refactorizado, uno documentado con `oxlint-disable` + motivo, ver `frontend/README.md`) |
| Streaming (SSE) del análisis IA | Hecho (opcional) — `POST /pokemon/{name}/analysis/stream`, verificado con tests (pre-flight vs mid-stream error) y en navegador; falta ver el texto real apareciendo palabra por palabra, eso necesita tu `OPENAI_API_KEY` |
| Rate limiting en `/analysis` y `/analysis/stream` | Hecho (opcional) — 5/60s por IP, compartido entre ambos endpoints, verificado con tests y en vivo (curl) |
| Structured output del LLM (JSON tipado en vez de texto libre) | Hecho (opcional) — `POST /pokemon/{name}/analysis/structured` con `client.chat.completions.parse` + Pydantic, botón separado en el frontend, verificado con tests y en navegador |

## Checklist final (auto-evaluación, mismo criterio que `fullstack-js-challenge/`)

- [x] `uv sync && uv run uvicorn app.main:app` levanta el backend sin tocar nada más
      que copiar `.env`.
- [x] `uv run pytest` corre y pasa (19/19) sin depender de internet ni de una API key real.
- [x] `npm install && npm run dev` levanta el frontend y muestra datos reales de PokeAPI.
- [x] `npm run test` corre y pasa (11/11) mockeando `fetch`.
- [x] `uv run ruff check .` y `npm run lint` corren limpios (0 findings).
- [x] El JSON de `/pokemon/{name}` calza exacto con el contrato de `ENUNCIADO.md`.
- [x] `docker compose up --build` levanta ambos servicios y responden (verificado).
- [x] La API key del LLM nunca llega al frontend — vive solo en `backend/.env`
      (git-ignorado).
- [x] Un 404 de Pokémon en `/analysis` corta ANTES de llamar al LLM (test dedicado:
      `test_post_analysis_pokemon_not_found_never_calls_llm`).

- [x] Verificado en un navegador real (Chrome, vía claude-in-chrome): búsqueda de
      "pikachu" renderiza la card completa, sprite, tipos, stats y habilidades. Acá
      apareció un bug real de CSS (layout comprimido por una mala interacción
      `margin: auto` + flexbox del `#root` de Vite) — ver "Decisiones de diseño" en
      `frontend/README.md` para el detalle. Ya arreglado y re-verificado.
- [x] El botón "Generar análisis IA" probado en navegador sin `OPENAI_API_KEY`: muestra
      el error controlado del backend en pantalla, no crashea ni queda colgado.

- [x] 404 verificado en navegador: buscar un nombre inexistente muestra "No existe ese
      Pokémon." al toque, sin romper la búsqueda siguiente (probado encadenando una
      búsqueda inválida → una válida, sin residuos del estado anterior en pantalla).
- [x] Cache TTL verificado con evidencia real (no solo el test): primer `GET
      /pokemon/charizard` tardó 0.15s (viaje real a PokeAPI), el segundo y tercero
      0.0007-0.0009s — ~200x más rápido, cache hit confirmado contra el server
      corriendo de verdad.
- [ ] `AbortController` (carrera de requests) — verificado solo por el test unitario
      con una promesa controlada a mano (`PokemonCard.test.tsx`), no manualmente en
      navegador. Es intencional: nuestro backend responde en <1ms con cache, así que
      ganarle la carrera a propósito escribiendo rápido no es reproducible de forma
      confiable a mano — un test con promesas controladas es la herramienta correcta
      para esto, no clickear rápido.

Pendiente: probar el camino feliz del LLM con una `OPENAI_API_KEY` real cargada en
`backend/.env` — nunca se ejecutó ese código contra el proveedor real, solo el camino
de error (sin key).
