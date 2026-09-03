import { useEffect, useState } from "react";
import { fetchPokemon } from "../api/pokemonApi";
import { PokemonNotFoundError } from "../api/errors";
import type { Pokemon } from "../types/pokemon";

type Status = "idle" | "loading" | "success" | "error";
type ErrorKind = "not_found" | "network" | null;

interface UsePokemonResult {
  data: Pokemon | null;
  status: Status;
  errorKind: ErrorKind;
  errorMessage: string | null;
}

export function usePokemon(name: string): UsePokemonResult {
  const [data, setData] = useState<Pokemon | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [errorKind, setErrorKind] = useState<ErrorKind>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    // Sin nombre no hay nada que sincronizar con el exterior (no hay fetch) —
    // el caso "input vacío" se resuelve más abajo derivándolo en el render,
    // no seteando estado acá adentro.
    if (!name.trim()) return;

    // Un AbortController por corrida del efecto: si `name` cambia antes de que
    // termine el fetch anterior, el cleanup lo aborta y esa respuesta vieja
    // nunca llega a pisar el estado de la búsqueda nueva.
    const controller = new AbortController();
    // Acá SÍ sincronizamos con algo externo (arrancamos un fetch): "loading"
    // no se puede derivar en el render, depende de si hay un request en vuelo.
    // oxlint-disable-next-line react/set-state-in-effect
    setStatus("loading");
    setErrorKind(null);
    setErrorMessage(null);

    fetchPokemon(name, controller.signal)
      .then((pokemon) => {
        setData(pokemon);
        setStatus("success");
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setData(null);
        setStatus("error");
        setErrorKind(err instanceof PokemonNotFoundError ? "not_found" : "network");
        setErrorMessage(err instanceof Error ? err.message : "Error desconocido");
      });

    return () => controller.abort();
  }, [name]);

  if (!name.trim()) {
    return { data: null, status: "idle", errorKind: null, errorMessage: null };
  }

  return { data, status, errorKind, errorMessage };
}
