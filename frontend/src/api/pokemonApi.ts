import type { Pokemon } from "../types/pokemon";
import { NetworkError, PokemonNotFoundError } from "./errors";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function fetchPokemon(name: string, signal?: AbortSignal): Promise<Pokemon> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/pokemon/${encodeURIComponent(name)}`, { signal });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new NetworkError("No se pudo conectar con el servidor");
  }

  if (response.status === 404) {
    throw new PokemonNotFoundError(name);
  }
  if (!response.ok) {
    throw new NetworkError(`El servidor respondió ${response.status}`);
  }
  return response.json();
}

export async function fetchAnalysis(name: string): Promise<string> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/pokemon/${encodeURIComponent(name)}/analysis`, {
      method: "POST",
    });
  } catch {
    throw new NetworkError("No se pudo conectar con el servidor");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: null }));
    throw new NetworkError(body.detail ?? `El servidor respondió ${response.status}`);
  }

  const data: { analysis: string } = await response.json();
  return data.analysis;
}
