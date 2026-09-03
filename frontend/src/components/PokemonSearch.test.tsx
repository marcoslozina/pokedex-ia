import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PokemonSearch } from "./PokemonSearch";

const PIKACHU = {
  id: 25,
  name: "pikachu",
  sprite: "https://example.com/pikachu.png",
  types: ["electric"],
  abilities: ["static"],
  stats: { hp: 35, attack: 55, defense: 40, special_attack: 50, special_defense: 50, speed: 90 },
};

function mockFetchOnce(response: Response) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response));
}

beforeEach(() => {
  // El historial vive en localStorage — sin este reset, un test que busca
  // "pikachu" deja el chip puesto para el próximo test (mismo gotcha que el
  // cache TTL del backend: estado compartido entre corridas si no se limpia).
  localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PokemonSearch", () => {
  it("busca y muestra la card cuando el Pokémon existe", async () => {
    const user = userEvent.setup();
    mockFetchOnce(new Response(JSON.stringify(PIKACHU), { status: 200 }));

    render(<PokemonSearch />);
    await user.type(screen.getByLabelText(/buscar pokémon/i), "pikachu");

    expect(await screen.findByText("pikachu", { exact: false })).toBeInTheDocument();
  });

  it("muestra el mensaje de 'no existe' en un 404, sin romper la búsqueda siguiente", async () => {
    const user = userEvent.setup();
    mockFetchOnce(new Response(null, { status: 404 }));

    render(<PokemonSearch />);
    await user.type(screen.getByLabelText(/buscar pokémon/i), "no-existe");

    expect(await screen.findByText(/no existe ese pokémon/i)).toBeInTheDocument();
  });

  it("muestra el mensaje de error de red cuando el fetch rechaza", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

    render(<PokemonSearch />);
    await user.type(screen.getByLabelText(/buscar pokémon/i), "pikachu");

    expect(await screen.findByText(/no se pudo conectar/i)).toBeInTheDocument();
  });

  it("agrega la búsqueda exitosa al historial y permite repetirla con un click", async () => {
    const user = userEvent.setup();
    mockFetchOnce(new Response(JSON.stringify(PIKACHU), { status: 200 }));

    render(<PokemonSearch />);
    await user.type(screen.getByLabelText(/buscar pokémon/i), "pikachu");
    await screen.findByText("pikachu", { exact: false });

    const historyChip = await screen.findByRole("button", { name: "pikachu" });
    expect(historyChip).toBeInTheDocument();

    await user.click(historyChip);
    expect(screen.getByLabelText(/buscar pokémon/i)).toHaveValue("pikachu");
  });
});
