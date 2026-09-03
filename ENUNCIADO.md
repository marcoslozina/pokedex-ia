# [v1] Pokédex IA — FastAPI + React + LLM — Challenge auto-impuesto

> Formato calcado del challenge real de `fullstack-js-challenge/`, pero con el stack que
> necesitás entrenar: **Python + FastAPI** de backend, **React** de frontend, e
> **integración con un LLM** como tercer eje. Te lo escribís vos mismo como si te lo
> mandara un RRHH, y lo resolvés en fases con Claude Code al lado — ver
> `PROMPTS_DESARROLLO_INCREMENTAL.md`.

## Qué evalúa esto (y por qué existe)

En una entrevista de "Python/AI Engineer" te van a mirar tres cosas al mismo tiempo:

1. ¿Sabés armar una API async prolija en FastAPI (capas, validación, manejo de errores,
   tests sin pegarle a la red real)?
2. ¿Sabés consumir un LLM desde el backend sin tirar la API key al frontend, con manejo
   de errores/timeouts, y entendés la diferencia entre respuesta completa vs streaming?
3. ¿Sabés armar un frontend React con hooks que consuma dos fuentes de datos distintas
   (un API REST clásico + un endpoint que habla con un LLM) manejando loading/error como
   corresponde?

Ninguna de las tres partes es difícil por separado. Lo que se evalúa es si las integrás
prolijamente. Es el mismo criterio que ya usaste en el challenge JS: que funcione, que
esté documentado, que cumpla el contrato exacto.

## El challenge está dividido en 3 partes

1. Un **backend** usando FastAPI, que consume la [PokeAPI](https://pokeapi.co/) (pública,
   sin auth) y la reformatea.
2. Un **frontend** cliente usando React, que muestra esos datos en pantalla.
3. Un endpoint que le pasa los datos del Pokémon a un **LLM** y devuelve un análisis en
   texto — mostrando que sabés integrar un modelo de lenguaje en un flujo de producto
   real, no solo pegarle a `chat.openai.com` a mano.

---

## 1. Backend

### La API externa

`https://pokeapi.co/api/v2/pokemon/{name}` — pública, no necesita key, sin rate limit
estricto (pero sé prolijo, no la machaques con `curl` en loop).

Devuelve un JSON enorme. A vos solo te interesa un subconjunto: nombre, id, sprite,
tipos, stats base, habilidades. **Tu API no debe reenviar el JSON crudo de PokeAPI** —
tiene que reformatearlo a un contrato propio, chico y estable, igual que en el challenge
JS reformateabas el CSV a un JSON propio.

Si el Pokémon no existe, PokeAPI responde 404. Tu API debe traducir eso a un 404 propio
con un mensaje claro, no reventar con un 500.

### Endpoint 1 — `GET /pokemon/{name}`

Busca el Pokémon en la PokeAPI y devuelve el subconjunto reformateado.

Respuesta 200:

```json
{
  "id": 25,
  "name": "pikachu",
  "sprite": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png",
  "types": ["electric"],
  "abilities": ["static", "lightning-rod"],
  "stats": {
    "hp": 35,
    "attack": 55,
    "defense": 40,
    "special_attack": 50,
    "special_defense": 50,
    "speed": 90
  }
}
```

Respuesta 404 (Pokémon inexistente):

```json
{ "detail": "Pokemon 'pikachuu' not found" }
```

### Endpoint 2 — `POST /pokemon/{name}/analysis`

Toma el Pokémon (lo vuelve a resolver internamente, no confíes en que el frontend te
mande los datos), arma un prompt con sus stats/tipos, y le pide a un LLM un análisis
corto (2-3 párrafos): rol competitivo probable, con qué tipos tiene ventaja/desventaja,
una curiosidad.

Respuesta 200:

```json
{ "name": "pikachu", "analysis": "Pikachu es un Pokémon eléctrico rápido pero frágil..." }
```

**No hardcodees el texto ni uses un mock por default** — el punto del ejercicio es la
integración real con la API del LLM (podés y debés mockearla en los *tests*, ver más
abajo, pero el código de producción debe llamar al proveedor real).

Reglas no negociables:

- La API key del LLM vive **solo** en el backend, vía variable de entorno. Si en algún
  momento la ves en una request de red del navegador, algo está mal diseñado.
- Si el LLM falla o tarda demasiado (timeout), tu endpoint responde un error controlado
  (502/504 con `detail`), nunca un 500 pelado ni cuelga la request para siempre.

### Requisitos técnicos del backend

- Python 3.11+, FastAPI, `httpx.AsyncClient` (nada de `requests` — es sync y bloquea el
  event loop, y eso es justo el tipo de pregunta que te hacen en una entrevista).
- Pydantic v2 para los schemas de request/response. `pydantic-settings` para la config
  (API keys, URLs, timeouts) — nunca `os.environ` desparramado por el código.
- Arquitectura en capas, mismo principio que en el challenge JS:
  ```
  routers/    → HTTP: recibe el request, llama al service, arma la respuesta
  services/   → lógica: hablar con PokeAPI, hablar con el LLM, reshape de datos
  schemas/    → modelos Pydantic (request/response)
  core/       → config, cliente HTTP compartido, excepciones propias
  ```
- Tests con `pytest` + `pytest-asyncio` + `respx` (mockea `httpx` — no pegarle a la red
  real ni a PokeAPI ni al LLM en los tests, exactamente la misma razón que documentaste
  vos mismo en la guía del challenge JS con Nock).
- CORS habilitado para que el frontend en otro puerto pueda pegarle.
- `uvicorn app.main:app --reload` para correr. Instrucciones exactas en el README que
  vas a escribir vos.

---

## 2. Frontend

Una SPA en React que:

1. Tiene un input de búsqueda por nombre de Pokémon (con **debounce** — no dispares un
   fetch por cada tecla).
2. Al encontrar el Pokémon, muestra: sprite, nombre, tipos (como badges/chips), stats
   (como barras o algo visual, no una tabla de números pelados), habilidades.
3. Tiene un botón separado, **"Generar análisis IA"**, que dispara el `POST
   /pokemon/{name}/analysis` — no se llama solo, es una acción explícita del usuario
   (pensá en el costo real de llamar a un LLM en cada búsqueda).
4. Maneja los tres estados de cada fetch por separado: `idle / loading / success /
   error`. Un 404 de "Pokémon no existe" se muestra distinto a un error de red.

### Requisitos técnicos del frontend

- React 18+, **funcional, con hooks** (`useState`, `useEffect`, y al menos un **custom
  hook** propio — por ejemplo `usePokemon(name)` — no todo la lógica pegada en el
  componente).
- **Vite** como bundler/dev server (no Create React App, no Webpack a mano).
- Fetch nativo o `axios`, a elección — pero si elegís uno, defendé por qué en el README.
- JavaScript o TypeScript, a elección. (Si elegís TS, mejor — es una señal fuerte en
  entrevistas de frontend/fullstack senior, y acá no hay un enunciado ajeno que te lo
  prohíba como en el challenge de Node.)
- Tests con **Vitest + React Testing Library** sobre al menos el custom hook y el
  componente principal (mockeando `fetch`).

---

## 3. Puntos opcionales (para lucir dominio real, no solo cumplir)

### Backend

- **Streaming** de la respuesta del LLM vía `StreamingResponse` (Server-Sent Events),
  para que el análisis aparezca palabra por palabra en el frontend — es la diferencia
  entre "sé llamar a un LLM" y "entiendo cómo se sirve un LLM en producción".
- **Cache en memoria con TTL** para `GET /pokemon/{name}` (no volver a pegarle a
  PokeAPI por el mismo nombre dentro de, digamos, 5 minutos).
- **Rate limiting** básico en `/analysis` (el LLM cuesta plata real por request — un
  entrevistador de nivel senior valora que pienses en esto sin que te lo pidan).
- **Structured output** del LLM: en vez de texto libre, pedirle que devuelva JSON con
  campos fijos (`resumen`, `rol_competitivo`, `curiosidad`) usando function
  calling/structured outputs del proveedor, y validarlo con Pydantic.

### Frontend

- Historial de las últimas 5 búsquedas (estado local o `localStorage`).
- Manejo de carrera de requests con `AbortController` (si el usuario busca "pika" y
  después completa "pikachu" rapidísimo, no puede ganar la respuesta vieja).

### Global

- Docker Compose para levantar backend + frontend con un solo comando.
- README con instrucciones de instalación, ejecución, variables de entorno necesarias,
  y las decisiones de diseño explicadas — igual que en el challenge JS: no solo "qué
  hace" sino "por qué así".

---

## Cómo lo evalúas vos mismo al terminar

Los mismos criterios que ya usaste una vez, adaptados:

- ¿Funciona de punta a punta con `npm install && npm run dev` / `uvicorn ...` sin tocar
  nada a mano más que setear la API key del LLM?
- ¿`pytest` corre y pasa sin tocar internet real?
- ¿El JSON de `/pokemon/{name}` calza exacto con el contrato de este documento?
- ¿Podés explicar, sin mirar el código, por qué separaste routers/services/schemas, por
  qué usaste `httpx.AsyncClient` y no `requests`, y por qué el botón de análisis IA no
  se dispara solo?

Si podés responder eso último sin dudar, terminaste el challenge de verdad — no solo lo
hiciste andar.
