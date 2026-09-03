import { useCallback, useState } from "react";
import { streamAnalysis } from "../api/pokemonApi";

// "loading": pedido en vuelo, todavía no llegó texto.
// "streaming": ya llegó al menos un pedazo, puede seguir llegando más.
type Status = "idle" | "loading" | "streaming" | "success" | "error";

interface UseAnalysisResult {
  analysis: string | null;
  status: Status;
  errorMessage: string | null;
  generate: () => void;
}

// Hook separado de usePokemon a propósito: el análisis IA es una acción
// explícita del usuario (botón), con su propio loading/error — no queremos
// que un fetch pise el estado del otro.
export function useAnalysis(name: string): UseAnalysisResult {
  const [analysis, setAnalysis] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const generate = useCallback(() => {
    setStatus("loading");
    setErrorMessage(null);
    setAnalysis(null);

    // IIFE porque `generate` expone una interfaz sync (dispara y listo) —
    // el que llama no espera una promesa, solo lee el estado del hook.
    (async () => {
      try {
        for await (const delta of streamAnalysis(name)) {
          setStatus("streaming");
          setAnalysis((prev) => (prev ?? "") + delta);
        }
        setStatus("success");
      } catch (err) {
        setStatus("error");
        setErrorMessage(err instanceof Error ? err.message : "Error desconocido");
      }
    })();
  }, [name]);

  return { analysis, status, errorMessage, generate };
}
