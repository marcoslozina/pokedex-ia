import { renderHook, waitFor } from "@testing-library/react";
import { act } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useStructuredAnalysis } from "./useStructuredAnalysis";

const STRUCTURED = {
  resumen: "Pikachu es rápido pero frágil.",
  rol_competitivo: "sweeper eléctrico",
  curiosidad: "Es la mascota de la franquicia.",
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("useStructuredAnalysis", () => {
  it("expone idle hasta que se llama generate, y success con los datos al resolver", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ name: "pikachu", analysis: STRUCTURED }), { status: 200 })
      )
    );

    const { result } = renderHook(() => useStructuredAnalysis("pikachu"));
    expect(result.current.status).toBe("idle");

    act(() => result.current.generate());

    await waitFor(() => expect(result.current.status).toBe("success"));
    expect(result.current.analysis).toEqual(STRUCTURED);
  });

  it("expone error con el detail del backend en una falla", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "LLM error: timeout" }), { status: 502 })
      )
    );

    const { result } = renderHook(() => useStructuredAnalysis("pikachu"));
    act(() => result.current.generate());

    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.errorMessage).toBe("LLM error: timeout");
  });
});
