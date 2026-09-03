import { useCallback, useState } from "react";
import { fetchStructuredAnalysis } from "../api/pokemonApi";
import type { StructuredAnalysis } from "../types/pokemon";

type Status = "idle" | "loading" | "success" | "error";

interface UseStructuredAnalysisResult {
  analysis: StructuredAnalysis | null;
  status: Status;
  errorMessage: string | null;
  generate: () => void;
}

// Hook separado de useAnalysis a propósito: no es un modo distinto del mismo
// flujo, es un endpoint distinto (/analysis/structured, no streameado) con
// su propio botón — mezclar los dos estados haría imposible distinguir
// "está streameando texto libre" de "está esperando el JSON estructurado".
export function useStructuredAnalysis(name: string): UseStructuredAnalysisResult {
  const [analysis, setAnalysis] = useState<StructuredAnalysis | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const generate = useCallback(() => {
    setStatus("loading");
    setErrorMessage(null);
    fetchStructuredAnalysis(name)
      .then((result) => {
        setAnalysis(result);
        setStatus("success");
      })
      .catch((err) => {
        setStatus("error");
        setErrorMessage(err instanceof Error ? err.message : "Error desconocido");
      });
  }, [name]);

  return { analysis, status, errorMessage, generate };
}
