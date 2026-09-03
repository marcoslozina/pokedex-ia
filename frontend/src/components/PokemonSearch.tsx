import { useEffect, useState } from "react";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { usePokemon } from "../hooks/usePokemon";
import { useSearchHistory } from "../hooks/useSearchHistory";
import { PokemonCard } from "./PokemonCard";

export function PokemonSearch() {
  const [query, setQuery] = useState("");
  const debouncedQuery = useDebouncedValue(query, 400);
  const { data, status, errorKind, errorMessage } = usePokemon(debouncedQuery);
  const { history, addSearch } = useSearchHistory();

  // Efecto separado del fetch en sí: reacciona a que la búsqueda llegó a
  // "success", no dispara ella misma ningún request.
  useEffect(() => {
    if (status === "success" && data) {
      addSearch(data.name);
    }
  }, [status, data, addSearch]);

  return (
    <div className="pokemon-search">
      <input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Buscar Pokémon (ej: pikachu)"
        aria-label="Buscar Pokémon"
      />

      {history.length > 0 && (
        <ul className="search-history" aria-label="búsquedas recientes">
          {history.map((name) => (
            <li key={name}>
              <button type="button" onClick={() => setQuery(name)}>
                {name}
              </button>
            </li>
          ))}
        </ul>
      )}

      {status === "loading" && <p>Buscando...</p>}

      {status === "error" && errorKind === "not_found" && (
        <p role="alert">No existe ese Pokémon.</p>
      )}
      {status === "error" && errorKind === "network" && (
        <p role="alert">No se pudo conectar, reintentá. ({errorMessage})</p>
      )}

      {status === "success" && data && <PokemonCard pokemon={data} />}
    </div>
  );
}
