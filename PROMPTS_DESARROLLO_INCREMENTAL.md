# Prompts para desarrollar el challenge en forma incremental

Esto no es una lista de tareas para que Claude te resuelva el challenge de una. Es una
secuencia de prompts, uno por fase, pensada para que cada paso sea chico, verificable, y
te deje algo funcionando **antes** de pasar al siguiente. La idea es la misma que en
`GUIA_DESARROLLO_DESDE_CERO.md`: entender el por qué de cada decisión, no solo tener el
código andando.

## Cómo usar este documento

1. Abrí una sesión de Claude Code parado en `challenges/fastapi-react-llm-challenge/`.
2. Pegá el prompt de la Fase 0 tal cual está escrito acá abajo. Nada más — no le sumes
   "y de paso hacé también la fase 3", porque ahí perdés el punto de ir incremental.
3. Cuando termine, **corré lo que te haya dejado corriendo** (`pytest`, `curl` al
   endpoint, lo que sea) y mirá el código que escribió antes de pasar a la fase
   siguiente. Si algo no entendés, preguntale "explicame por qué elegiste X" antes de
   avanzar — esa pregunta es más valiosa que el código en sí.
4. Recién ahí pegás el prompt de la fase siguiente, en la misma sesión (así conserva
   contexto de lo que ya se hizo).
5. Si en algún punto Claude te propone saltarse una fase o mezclar dos, frenalo — el
   objetivo es el proceso, no la velocidad.

Cada fase tiene: **qué vas a entender al terminarla** (el concepto de entrevista que
estás entrenando) y el **prompt** para pegar.

---

## Fase 0 — Setup y contrato (sin código de producto)

**Qué vas a entender:** por qué "contrato primero, código después" no es una frase
linda sino lo que evita que reescribas el frontend cuando cambies el backend a mitad de
camino.

**Prompt:**

> Estamos en `challenges/fastapi-react-llm-challenge/`. Ya existe `ENUNCIADO.md` con el
> contrato completo del challenge (backend FastAPI + frontend React + integración LLM
> sobre datos de Pokémon). Quiero que en esta fase SOLO hagas lo siguiente, sin escribir
> código de la app todavía:
>
> 1. Armá la estructura de carpetas vacía para `backend/` (con `app/routers`,
>    `app/services`, `app/schemas`, `app/core`, `tests/`) y `frontend/` (vacía, la vamos
>    a poblar con `npm create vite@latest` en la fase de frontend, no la generes vos
>    todavía).
> 2. Armá el `backend/pyproject.toml` (o `requirements.txt`, decime cuál preferís vos y
>    por qué antes de elegir) con las dependencias: fastapi, uvicorn, httpx,
>    pydantic-settings, pytest, pytest-asyncio, respx, y el SDK oficial de OpenAI.
> 3. Escribime un `backend/.env.example` con las variables de entorno que vamos a
>    necesitar (API key del LLM, timeout, etc.) — sin valores reales.
> 4. NO implementes ningún endpoint todavía. Terminá explicándome en 3-4 líneas el plan
>    de capas que vas a seguir para el endpoint de `/pokemon/{name}`.

---

## Fase 1 — Explorar la PokeAPI real antes de asumir nada

**Qué vas a entender:** el mismo error que evitaste en el challenge JS (mirar solo el
ejemplo feliz del enunciado) aplica acá. Antes de programar el reshape, tenés que ver la
forma real del JSON de PokeAPI.

**Prompt:**

> Antes de escribir el service, quiero que le pegues con `curl` (o me digas los comandos
> para que los corra yo) a `https://pokeapi.co/api/v2/pokemon/pikachu` y a
> `https://pokeapi.co/api/v2/pokemon/nombre-que-no-existe`, y me muestres/expliques:
> 1. Dónde están dentro del JSON real los campos que necesitamos (`id`, `name`, sprite,
>    `types`, `abilities`, `stats`) — la forma real es más anidada que el contrato chico
>    que definimos en `ENUNCIADO.md`.
> 2. Qué status code y body devuelve PokeAPI cuando el Pokémon no existe, para que
>    sepamos qué excepción atrapar en el service.
> No escribas código todavía, solo quiero el mapeo antes de implementar el reshape.

---

## Fase 2 — Backend: `GET /pokemon/{name}`

**Qué vas a entender:** `httpx.AsyncClient` vs `requests`, manejo de errores con
excepciones propias por capa, y por qué el router no debería tener lógica de negocio.

**Prompt:**

> Con el mapeo de la Fase 1, implementá el endpoint `GET /pokemon/{name}` completo:
> - `app/services/pokeapi.py`: función async que llama a PokeAPI con
>   `httpx.AsyncClient`, y reshapea la respuesta al contrato de `ENUNCIADO.md`. Si
>   PokeAPI devuelve 404, levantá una excepción propia (no un `HTTPException` acá, eso
>   es cosa del router).
> - `app/schemas/pokemon.py`: el modelo Pydantic de la respuesta.
> - `app/routers/pokemon.py`: el endpoint, que atrapa la excepción del service y la
>   traduce a un 404 con el `detail` que pide el contrato.
> - `app/core/config.py`: settings con `pydantic-settings` (URL base de PokeAPI,
>   timeout del cliente httpx).
> - `app/main.py`: la app de FastAPI con CORS habilitado y el router montado.
>
> Cuando termines, decime el comando exacto para levantar el server y probarlo con curl
> a mano — quiero correrlo yo antes de seguir.

---

## Fase 3 — Backend: tests del endpoint de Pokémon

**Qué vas a entender:** por qué mockear la red con `respx` no es "hacer trampa" sino la
única forma de tener un test suite rápido y determinístico — mismo argumento que hiciste
con Nock en el challenge JS.

**Prompt:**

> Escribime los tests de `GET /pokemon/{name}` en `backend/tests/` usando `pytest` +
> `pytest-asyncio` + `respx` para mockear las llamadas a PokeAPI. Quiero al menos estos
> casos:
> 1. Pokémon existente → 200 con el shape exacto del contrato.
> 2. Pokémon inexistente → 404 con el `detail` esperado.
> 3. PokeAPI caída/timeout → tu endpoint responde un error controlado (no un 500 pelado
>    ni un traceback crudo).
>
> Ningún test debe pegarle a la red real. Corré `pytest -v` al final y mostrame que
> pasan todos antes de darlo por terminado.

---

## Fase 4 — Backend: integración con el LLM

**Qué vas a entender:** cómo se arma un prompt a partir de datos estructurados, por qué
la API key nunca sale del backend, y qué pinta tiene el manejo de timeout/error de un
proveedor externo que además cuesta plata por request (no es "otra PokeAPI").

**Prompt:**

> Implementá `POST /pokemon/{name}/analysis`:
> - `app/services/llm.py`: función async que arma un prompt con los datos del Pokémon
>   (reusá el service de la Fase 2 para resolverlo, no confíes en un body que mande el
>   frontend) y llama al SDK de OpenAI (o Anthropic, decime cuál te resulta más natural
>   dado que ya laburaste con Vertex/Anthropic en RegVault, y explicame la diferencia de
>   integrarlo si cambiáramos de proveedor).
> - Manejo explícito de timeout y de error del proveedor (rate limit, API caída) → un
>   502/504 controlado, nunca un 500 pelado.
> - La API key sale de `Settings` (Fase 0/2), nunca hardcodeada ni logueada.
> - `app/schemas/analysis.py` para el response.
> - El router correspondiente en `app/routers/pokemon.py` o uno nuevo, a tu criterio —
>   explicame por qué elegiste esa organización.
>
> Antes de que pruebe esto necesito tener seteada mi propia API key en `.env` — avisame
> exactamente qué variable necesitás y en qué formato.

---

## Fase 5 — Backend: tests del endpoint de análisis

**Qué vas a entender:** cómo se mockea un cliente de LLM sin gastar tokens reales en
cada corrida de tests, y por qué eso importa más acá que en cualquier otro mock del
challenge (esto sale plata de verdad).

**Prompt:**

> Escribime los tests de `POST /pokemon/{name}/analysis`, mockeando el cliente del LLM
> (no la librería HTTP genérica esta vez, sino la llamada al SDK específico) para que
> ningún test consuma tokens reales. Casos: éxito, Pokémon inexistente (debe fallar
> antes de siquiera llamar al LLM — verificá con un mock que assert que NO se llamó),
> y timeout/error del proveedor. Corré `pytest -v` y confirmame que pasan todos.

---

## Fase 6 — Frontend: setup y consumo del endpoint de Pokémon

**Qué vas a entender:** por qué Vite y no CRA, y cómo se estructura un custom hook que
encapsula un fetch con sus tres estados (loading/error/success) en vez de tener esa
lógica pegada en el componente.

**Prompt:**

> En `frontend/`, inicializá el proyecto con Vite (React, JavaScript o TypeScript — vos
> elegís y me explicás la decisión). Después implementá:
> - Un custom hook `usePokemon(name)` que llame a `GET /pokemon/{name}` del backend y
>   exponga `{ data, loading, error }`.
> - Un componente `PokemonSearch` con un input de búsqueda **con debounce** (explicame
>   por qué el debounce va en el componente y no en el hook, o al revés, según cómo lo
>   implementes).
> - Un componente `PokemonCard` que muestre sprite, nombre, tipos (badges) y stats
>   (algo visual, no una tabla pelada) cuando `usePokemon` tenga datos.
>
> No implementes el botón de análisis IA todavía, eso es la fase siguiente. Dejame el
> comando para levantar `npm run dev` y probarlo contra el backend ya corriendo.

---

## Fase 7 — Frontend: estados de error y carrera de requests

**Qué vas a entender:** la diferencia entre "no encontré el Pokémon" (404, error de
producto) y "se cayó la red" (error técnico) en la UI, y por qué un `AbortController`
evita el bug clásico de "busco rápido dos veces y me gana la respuesta vieja" — pregunta
de entrevista frecuente en frontend senior.

**Prompt:**

> Sobre lo hecho en la Fase 6: quiero que `usePokemon` distinga en la UI un 404 (mensaje
> tipo "no existe ese Pokémon") de un error de red genérico (mensaje tipo "no se pudo
> conectar, reintentá"). Además, agregá manejo de `AbortController` en el hook para que
> si el usuario dispara una nueva búsqueda antes de que termine la anterior, la
> respuesta vieja no pise a la nueva. Explicame con un ejemplo concreto en qué escenario
> se hubiera visto el bug si no lo arreglábamos.

---

## Fase 8 — Frontend: botón de análisis IA

**Qué vas a entender:** por qué una llamada a un LLM en el frontend es una acción
explícita del usuario y no un side-effect automático de otro fetch — tanto por costo
como por UX (loading states más largos que un fetch normal).

**Prompt:**

> Agregá al `PokemonCard` un botón "Generar análisis IA" que dispare `POST
> /pokemon/{name}/analysis` (otro custom hook, `useAnalysis` o similar, con sus propios
> loading/error/success — no reuses el estado de `usePokemon`). Mientras carga, mostrá
> un loading state distinto al de la búsqueda de Pokémon (esto puede tardar varios
> segundos, un LLM no responde en 100ms). El botón se deshabilita mientras hay una
> request en curso.

---

## Fase 9 — Frontend: tests

**Qué vas a entender:** cómo se testea un componente que depende de un fetch, mockeando
la red en el nivel del test en vez de pegarle al backend real — el mismo principio de
Nock/respx pero del lado del cliente, con Vitest.

**Prompt:**

> Escribime tests con Vitest + React Testing Library para `usePokemon` (o el hook
> equivalente) y para `PokemonCard`, mockeando `fetch`. Casos mínimos: búsqueda exitosa
> muestra los datos, búsqueda de Pokémon inexistente muestra el mensaje de error
> correcto, y el botón de análisis IA muestra su propio loading mientras la promesa no
> resuelve. Corré la suite y confirmame que pasa todo.

---

## Fase 10 — Opcionales (elegí 1 o 2, no los ocho de una)

**Qué vas a entender:** cada uno de estos es una pregunta de entrevista hecha código.
No los hagas todos de una — elegí el que más te intriga y pedímelo como fase aislada,
igual que las anteriores. Algunas ideas de prompt, una por opcional:

- *Streaming*: "Convertí `/pokemon/{name}/analysis` a `StreamingResponse` con SSE, y
  actualizá `useAnalysis` en el frontend para ir mostrando el texto a medida que llega."
- *Cache con TTL*: "Agregá un cache en memoria con TTL de 5 minutos en
  `services/pokeapi.py` para no repetir llamadas a PokeAPI por el mismo nombre, y
  mostrame cómo lo testeás sin depender de `time.sleep`."
- *Rate limiting*: "Agregá rate limiting básico en `/analysis` (por IP, en memoria) y
  explicame qué harías distinto en producción con más de una instancia corriendo."
- *Structured output*: "Cambiá el prompt del LLM para que devuelva JSON estructurado
  (`resumen`, `rol_competitivo`, `curiosidad`) usando structured outputs del proveedor,
  validado con Pydantic en vez de texto libre."
- *Docker*: "Armame un `docker-compose.yml` que levante backend y frontend con un solo
  comando, igual que en `fullstack-js-challenge/`."

---

## Fase 11 — Cierre: README y auto-checklist

**Qué vas a entender:** documentar decisiones de diseño (no solo "cómo correrlo") es
parte de la entrega, no un anexo — es lo que te permite responder en la entrevista "por
qué lo hiciste así" sin releer tu propio código.

**Prompt:**

> Escribime el `README.md` de este challenge: instrucciones de instalación y ejecución
> de backend y frontend, variables de entorno necesarias, y una sección de decisiones de
> diseño explicando por qué elegimos httpx async, la separación en capas, por qué el
> análisis IA es una acción explícita y no automática, y qué opcionales implementamos y
> cuáles no (y por qué). Después armame un checklist final tipo el de
> `GUIA_DESARROLLO_DESDE_CERO.md`, adaptado a este challenge, para que yo mismo lo
> repase antes de decir que está terminado.

---

## Después de terminar

Una vez que completes todas las fases (o las que hayas elegido), lo ideal es que
escribas vos mismo, sin ayuda, un documento corto tipo
`GUIA_DESARROLLO_DESDE_CERO.md` pero para este challenge — el proceso de escribirlo es
lo que fija el conocimiento para cuando te pregunten "contame un proyecto donde
integraste un LLM" en una entrevista real.
