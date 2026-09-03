import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { usePokemon } from "./usePokemon";

const PIKACHU = {
  id: 25,
  name: "pikachu",
  sprite: "https://example.com/pikachu.png",
  types: ["electric"],
  abilities: ["static"],
  stats: { hp: 35, attack: 55, defense: 40, special_attack: 50, special_defense: 50, speed: 90 },
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("usePokemon", () => {
  it("busca exitosamente y devuelve status success con los datos", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify(PIKACHU), { status: 200 }))
    );

    const { result } = renderHook(() => usePokemon("pikachu"));

    await waitFor(() => expect(result.current.status).toBe("success"));
    expect(result.current.data).toEqual(PIKACHU);
    expect(result.current.errorKind).toBeNull();
  });

  it("distingue un 404 (not_found) de un error de red (network)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(null, { status: 404 }))
    );

    const { result } = renderHook(() => usePokemon("no-existe"));

    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.errorKind).toBe("not_found");
  });

  it("marca network cuando el fetch rechaza (backend caído)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

    const { result } = renderHook(() => usePokemon("pikachu"));

    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.errorKind).toBe("network");
  });
});
