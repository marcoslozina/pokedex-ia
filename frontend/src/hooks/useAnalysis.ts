import { useCallback, useState } from "react";
import { fetchAnalysis } from "../api/pokemonApi";

type Status = "idle" | "loading" | "success" | "error";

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
    fetchAnalysis(name)
      .then((text) => {
        setAnalysis(text);
        setStatus("success");
      })
      .catch((err) => {
        setStatus("error");
        setErrorMessage(err instanceof Error ? err.message : "Error desconocido");
      });
  }, [name]);

  return { analysis, status, errorMessage, generate };
}
