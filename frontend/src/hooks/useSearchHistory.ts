import { useCallback, useState } from "react";

const STORAGE_KEY = "pokedex-ia:search-history";
const MAX_ITEMS = 5;

function readStoredHistory(): string[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as string[]) : [];
  } catch {
    // localStorage puede no estar disponible (modo privado, cuota llena) —
    // el historial sigue andando en memoria para esta sesión, solo no persiste.
    return [];
  }
}

interface UseSearchHistoryResult {
  history: string[];
  addSearch: (name: string) => void;
}

export function useSearchHistory(): UseSearchHistoryResult {
  const [history, setHistory] = useState<string[]>(readStoredHistory);

  const addSearch = useCallback((name: string) => {
    setHistory((prev) => {
      const next = [name, ...prev.filter((item) => item !== name)].slice(0, MAX_ITEMS);
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      } catch {
        // ver comentario en readStoredHistory
      }
      return next;
    });
  }, []);

  return { history, addSearch };
}
