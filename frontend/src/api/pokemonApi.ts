import type { Pokemon, StructuredAnalysis } from "../types/pokemon";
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

export async function fetchStructuredAnalysis(name: string): Promise<StructuredAnalysis> {
  let response: Response;
  try {
    response = await fetch(
      `${API_BASE_URL}/pokemon/${encodeURIComponent(name)}/analysis/structured`,
      { method: "POST" },
    );
  } catch {
    throw new NetworkError("No se pudo conectar con el servidor");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: null }));
    throw new NetworkError(body.detail ?? `El servidor respondió ${response.status}`);
  }

  const data: { analysis: StructuredAnalysis } = await response.json();
  return data.analysis;
}

type StreamFrame = { delta: string } | { error: string };

// Generador async: yieldea cada pedacito de texto a medida que llega del
// backend, en vez de esperar la respuesta completa como fetchAnalysis.
export async function* streamAnalysis(name: string): AsyncGenerator<string, void, void> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/pokemon/${encodeURIComponent(name)}/analysis/stream`, {
      method: "POST",
    });
  } catch {
    throw new NetworkError("No se pudo conectar con el servidor");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: null }));
    throw new NetworkError(body.detail ?? `El servidor respondió ${response.status}`);
  }
  if (!response.body) {
    throw new NetworkError("El servidor no devolvió un stream");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const rawEvent = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      boundary = buffer.indexOf("\n\n");

      const payload = rawEvent.startsWith("data: ") ? rawEvent.slice(6) : rawEvent;
      if (payload === "[DONE]") return;

      const frame = JSON.parse(payload) as StreamFrame;
      if ("error" in frame) throw new NetworkError(frame.error);
      yield frame.delta;
    }
  }
}
