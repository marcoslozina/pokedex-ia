# Pokedex IA — Frontend (React + Vite + TypeScript)

SPA que busca un Pokémon por nombre, muestra sus datos, y permite pedirle a un LLM
(vía el backend) un análisis competitivo con un click.

## Correrlo

```bash
npm install
npm run dev   # http://localhost:5173, apunta a http://localhost:8000 por default
```

Necesita el backend corriendo (ver `../backend/README.md`). Para apuntar a otra URL,
seteá `VITE_API_BASE_URL` (no hay `.env` versionado por default, ver `src/api/pokemonApi.ts`).

## Tests

```bash
npm run test
```

## Lint

```bash
npm run lint
```

Vitest + React Testing Library, mockeando `fetch` con `vi.stubGlobal` — ningún test
pega contra un backend real.

## Estructura

```
src/
  types/pokemon.ts        tipos compartidos (espejo del contrato del backend)
  api/
    errors.ts              PokemonNotFoundError vs NetworkError (error de producto vs técnico)
    pokemonApi.ts           fetch tipado a los dos endpoints
  hooks/
    usePokemon.ts               fetch de GET /pokemon/{name}, con AbortController + debounce upstream
    useAnalysis.ts               consume el stream SSE de POST /pokemon/{name}/analysis/stream
    useStructuredAnalysis.ts     fetch de POST /pokemon/{name}/analysis/structured (JSON tipado)
    useDebouncedValue.ts         hook genérico de debounce, reusado por PokemonSearch
    useSearchHistory.ts          últimas 5 búsquedas exitosas en localStorage
  components/
    PokemonSearch.tsx       input + historial + estados de búsqueda (loading/not_found/network/success)
    PokemonCard.tsx         datos del Pokémon + botón de análisis IA
```

`useSearchHistory` guarda las últimas 5 búsquedas exitosas en `localStorage`
(namespaced bajo `pokedex-ia:search-history`, con `try/catch` porque `localStorage`
puede no estar disponible — modo privado, cuota llena). Se renderizan como chips
clickeables arriba de la card; clickear uno repite esa búsqueda.

## Decisiones de diseño

- **Vite, no Create React App**: CRA está deprecado y esconde el toolchain; Vite es lo
  que un frontend senior elige hoy, y no hay ningún enunciado ajeno (como en el
  challenge JS) que obligue a armar Webpack a mano acá.
- **TypeScript en modo `strict` + `noUncheckedIndexedAccess`**: el template de Vite no
  lo activa por default en esta versión — se agregó a mano en `tsconfig.app.json`. Sin
  esto, "usamos TypeScript" es solo la extensión del archivo; `any` implícito y accesos
  no chequeados a índices pasan sin avisar. El código ya compilaba limpio con `strict`
  encendido (no hizo falta tocar nada más), lo cual es la mejor señal de que se escribió
  con tipos en mente desde el principio, no que se activó strict después y se parcheó.
- **`usePokemon` y `useAnalysis` son hooks separados**, cada uno con su propio
  `status`/`error`, aunque ambos terminan en la misma `PokemonCard`. Un solo hook
  compartido haría que el loading del análisis IA (que tarda segundos, un LLM real) pise
  visualmente al loading de la búsqueda (que tarda milisegundos).
- **`AbortController` en `usePokemon`**: cada corrida del `useEffect` crea su propio
  controller y el cleanup lo aborta. Si el usuario tipea "pika" y completa "pikachu"
  antes de que responda la primera búsqueda, la respuesta de "pika" nunca llega a pisar
  el estado de "pikachu" — es el bug clásico de carrera de requests en un input de
  búsqueda con fetch.
- **Debounce en el input, no en el hook**: `useDebouncedValue` es genérico y vive
  separado de `usePokemon` — el hook de datos no necesita saber que existe un input de
  texto detrás; solo reacciona a que su parámetro `name` cambió.
- **404 vs error de red distinguidos explícitamente** (`errorKind: 'not_found' |
  'network'`) en vez de un solo string de error — la UI necesita mostrar mensajes
  distintos ("no existe ese Pokémon" vs "no se pudo conectar, reintentá"), y eso requiere
  que el tipo de error sobreviva desde `pokemonApi.ts` hasta el componente.

## Streaming (SSE) del análisis IA

`useAnalysis` ya no espera la respuesta completa del backend: consume
`POST /pokemon/{name}/analysis/stream` con `fetch` + `response.body.getReader()`,
parseando eventos SSE (`data: {...}\n\n`) a mano — no un `EventSource`, porque
`EventSource` nativo del navegador solo soporta `GET` (y esto es un `POST`, a
propósito: es una acción con costo real, no algo que se dispare solo).

Un detalle de estado que vale la pena explicar: el hook tiene un status
`"streaming"` además de `"loading"` — `"loading"` es "pedido en vuelo, todavía sin
texto", `"streaming"` es "ya hay texto parcial, puede seguir llegando más". El botón
queda deshabilitado en ambos, pero la UI solo puede mostrar el `<span>` de cursor
parpadeante cuando hay algo que mostrar. Sin esa distinción, `PokemonCard` no tendría
forma de saber si mostrar "generando..." o el texto que ya llegó.

El test de esto (`PokemonCard.test.tsx`) arma un `ReadableStream` real controlado a
mano (un `push(delta)` por chunk) en vez de mockear una sola respuesta — así se puede
verificar el estado intermedio "streaming" con texto parcial en pantalla, no solo el
resultado final.

## Lo que dice el linter, y qué hicimos con cada warning

`oxlint` marcó dos `setState` síncronos dentro del `useEffect` de `usePokemon`
(regla `react/set-state-in-effect`). Los tratamos distinto a propósito:

- El branch de "input vacío → resetear a idle" **se sacó del efecto**: no sincroniza
  con nada externo (no hay fetch), así que ahora se deriva directo en el render
  (`if (!name.trim()) return { data: null, status: "idle", ... }`) en vez de llamar
  `setState` dentro del efecto. Es el fix real que sugiere el propio mensaje del
  linter.
- El `setStatus("loading")` justo antes de arrancar el fetch **se dejó, con un
  `oxlint-disable-next-line` explicando por qué**: ahí sí sincronizamos con algo
  externo (un request HTTP en vuelo), que es exactamente el caso que React
  documenta como el uso correcto de un efecto. No hay forma de "derivarlo en el
  render" porque depende de si hay una promesa pendiente. Silenciar warnings de
  linter sin motivo es trampa; explicar por qué uno no aplica es criterio.

## Un bug real que encontramos probándolo en el navegador (no leyendo el código)

`.app` tenía `margin: 0 auto` para centrarse, algo que funciona siempre en layout de
bloque normal. El problema: el `#root` que genera el template de Vite es un
`display: flex; flex-direction: column`, y en flexbox un margen `auto` en el eje
cruzado **desactiva el `align-items: stretch` por default** — el ítem pasa a
encogerse a su contenido en vez de estirarse hasta `max-width`. Resultado: todo el
layout se renderizaba a ~270px de ancho real en vez de los 480px pensados, y las
barras de stats (que dependen de ese ancho vía CSS Grid `1fr`) se veían como líneas
casi invisibles en vez de barras. Se arregló con `width: 100% + max-width: 480px +
align-self: center` en vez de `margin: 0 auto` — así el ancho queda definido
explícitamente (no depende del cálculo de stretch) y el `align-self` solo se ocupa de
la posición, no del tamaño. Esto nunca lo hubiéramos visto solo mirando el código o
corriendo `tsc`/`vitest` — hizo falta abrirlo en el navegador.
