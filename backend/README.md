# Pokedex IA — Backend (FastAPI)

API REST que consume la [PokeAPI](https://pokeapi.co/) pública, la reformatea a un
contrato propio, y expone un segundo endpoint que le pasa esos datos a un LLM (OpenAI)
para generar un análisis competitivo corto.

## Correrlo

```bash
cp env.example .env   # completá OPENAI_API_KEY con tu key real
uv sync
uv run uvicorn app.main:app --reload   # http://localhost:8000
```

Sin `.env`/`OPENAI_API_KEY`, `GET /pokemon/{name}` funciona igual (no depende del LLM);
`POST /pokemon/{name}/analysis` responde un 502 controlado en vez de explotar — ver
"Decisiones de diseño" más abajo.

## Tests

```bash
uv run pytest -v
```

## Lint

```bash
uv run ruff check .
uv run ruff format --check .
```

Ningún test toca la red real: `respx` mockea PokeAPI, `unittest.mock` mockea el cliente
de OpenAI. Corren en milisegundos y no gastan tokens.

## Endpoints

### `GET /pokemon/{name}`

```json
{
  "id": 25,
  "name": "pikachu",
  "sprite": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png",
  "types": ["electric"],
  "abilities": ["static", "lightning-rod"],
  "stats": {
    "hp": 35, "attack": 55, "defense": 40,
    "special_attack": 50, "special_defense": 50, "speed": 90
  }
}
```

- `404 {"detail": "Pokemon '<name>' not found"}` si no existe.
- `502 {"detail": "PokeAPI error: ..."}` si PokeAPI no responde (timeout, 5xx).
- Cacheado en memoria con TTL (`POKEAPI_CACHE_TTL_SECONDS`, default 300s) por nombre.

### `POST /pokemon/{name}/analysis`

```json
{ "name": "pikachu", "analysis": "Pikachu es un Pokémon eléctrico rápido pero frágil..." }
```

- Resuelve el Pokémon internamente (no confía en un body del frontend) → un 404 sale
  **antes** de llamar al LLM, así no se gasta un solo token en un nombre inválido.
- `502 {"detail": "LLM error: ..."}` si el proveedor falla, tarda, o faltan credenciales.

### `POST /pokemon/{name}/analysis/stream`

Misma idea, pero streameada: `Content-Type: text/event-stream`, un evento SSE por
pedazo de texto a medida que el LLM lo genera:

```
data: {"delta": "Pikachu es"}

data: {"delta": " un Pokémon eléctrico..."}

data: [DONE]
```

Mismo pre-flight que la versión no-streameada (404 y errores de conexión al LLM
salen como status codes normales, **antes** de que se abra el stream). La diferencia
importa para el caso en que el LLM falla **a mitad del streaming**, después de que el
200 y el primer chunk ya salieron por el cable: ahí ya no se puede cambiar el status
code, así que el error viaja como un evento SSE más (`data: {"error": "..."}`) en vez
de una respuesta HTTP de error. Ver `app/services/llm.py` (`start_stream` vs
`iter_stream_chunks`) y los tests en `tests/test_analysis_stream_endpoint.py`, que
cubren los tres casos por separado.

## Estructura

```
app/
  routers/    HTTP: recibe el request, llama al service, traduce excepciones a status codes
  services/   lógica: pokeapi.py (fetch + reshape + cache), llm.py (prompt + llamada al LLM)
  schemas/    modelos Pydantic de request/response
  core/       config.py (Settings), exceptions.py, cache.py (TTLCache genérico)
tests/        pytest + respx (red) + unittest.mock (LLM)
```

### `POST /pokemon/{name}/analysis/structured`

```json
{
  "name": "pikachu",
  "analysis": {
    "resumen": "...",
    "rol_competitivo": "...",
    "curiosidad": "..."
  }
}
```

Mismo pre-flight que los otros dos. La diferencia de fondo: no parseamos texto libre
a mano con regex/`json.loads` cruzando los dedos — le pasamos el modelo Pydantic
`StructuredAnalysis` directo como `response_format` a `client.chat.completions.parse`
(structured outputs), y el proveedor garantiza que la respuesta cumple ese schema. Si
el proveedor rechaza completarlo (`message.parsed is None`, ej. por un filtro de
contenido), lo tratamos como una falla del proveedor más → `502`, no un 200 con un
campo vacío.

## Rate limiting

`POST /pokemon/{name}/analysis` y `.../analysis/stream` comparten el mismo límite: 5
pedidos cada 60s **por IP** (`ANALYSIS_RATE_LIMIT_MAX` / `ANALYSIS_RATE_LIMIT_WINDOW_SECONDS`
en `.env`), implementado como una FastAPI `Depends`, no como lógica pegada en el
handler — así se ve declarativamente en la firma del endpoint qué política aplica,
sin leer el cuerpo de la función.

Dos decisiones de diseño que vale la pena poder defender:

- **Cuenta TODOS los intentos, no solo los que llegan a costar tokens reales.** Un
  404 o un 502 (LLM caído) también gastan cupo. Es a propósito: el objetivo acá es
  proteger el endpoint de ser hammereado, no solo el costo del LLM — y contar solo
  éxitos dejaría a alguien pegarle sin límite a nombres que sabe que van a fallar.
- **El límite es por IP, no por Pokémon**, y **se comparte entre `/analysis` y
  `/analysis/stream`** (mismo singleton `analysis_rate_limiter`) — pedir 5 análisis de
  Pokémon distintos, o 5 veces el mismo, o una mezcla entre streameado y no
  streameado, gasta el mismo cupo. El costo real (llamadas al LLM) es el mismo.

## Decisiones de diseño

- **`httpx.AsyncClient`, no `requests`**: `requests` es sync y bloquea el event loop de
  FastAPI — con tráfico concurrente, una llamada lenta a PokeAPI frena a todos los demás
  requests que esté sirviendo el proceso.
- **Excepciones propias por capa**: `services/` lanza `PokemonNotFoundError` /
  `ExternalServiceError`, nunca `HTTPException` — esa traducción a status code es
  responsabilidad exclusiva del router. Así el service es reusable (p.ej. desde
  `llm.py`, que llama a `pokeapi.get_pokemon` directamente) sin acoplarse a FastAPI.
- **`OpenAIError`, no `APIError`, en el `except` de `llm.py`**: la excepción de
  "faltan credenciales" la tira el *constructor* del cliente (`AsyncOpenAI(...)`) como
  `OpenAIError` genérico, no como `APIError` (que es para errores de una llamada ya
  hecha). Atrapar solo `APIError` dejaba pasar un 500 pelado exactamente en el caso más
  común de configuración mal hecha — se encontró este bug corriendo el endpoint a mano
  sin `.env`, no leyendo el código.
- **`CMD ["uv", "run", "--no-sync", ...]` en el Dockerfile, no `uv run` a secas**: sin
  `--no-sync`, `uv run` reconcilia el venv contra `uv.lock` en CADA arranque del
  contenedor — incluyendo el grupo `[dev]` (`ruff`, `pytest`), a pesar de que el build
  ya corrió `uv sync --frozen --no-dev`. Se detectó viendo los logs del contenedor:
  bajaba `ruff` (9.8MB) y `pygments` de internet al arrancar, agregando latencia y una
  dependencia de red en runtime que una imagen ya buildeada no debería tener. Con
  `--no-sync` el contenedor arranca directo, sin tocar la red, y el venv de producción
  queda lean (verificado: `ruff` no está instalado adentro del contenedor).
- **Cache TTL simple, no Redis**: para el volumen de este challenge, un dict en memoria
  con expiración por entrada alcanza y sobra. La pieza reusable (`TTLCache`) recibe un
  `clock` inyectable para poder testear el vencimiento sin `time.sleep` real.
- **El cache es un singleton a nivel módulo** → los tests necesitan un fixture
  `autouse` que lo resetea entre corridas (`tests/conftest.py`), si no un test que puebla
  el cache con "pikachu" hace que un test posterior (que espera un fallo de red mockeado)
  reciba en cambio el valor cacheado del test anterior. Es el mismo tipo de gotcha que
  documentaste en la guía del challenge JS con los archivos CSV "vacíos".
