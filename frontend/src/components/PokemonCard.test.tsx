import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PokemonCard } from "./PokemonCard";
import type { Pokemon } from "../types/pokemon";

const PIKACHU: Pokemon = {
  id: 25,
  name: "pikachu",
  sprite: "https://example.com/pikachu.png",
  types: ["electric"],
  abilities: ["static", "lightning-rod"],
  stats: { hp: 35, attack: 55, defense: 40, special_attack: 50, special_defense: 50, speed: 90 },
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PokemonCard", () => {
  it("muestra nombre, tipos, stats y habilidades del Pokémon", () => {
    render(<PokemonCard pokemon={PIKACHU} />);

    expect(screen.getByText("pikachu", { exact: false })).toBeInTheDocument();
    expect(screen.getByText("electric")).toBeInTheDocument();
    expect(screen.getByText("static")).toBeInTheDocument();
    expect(screen.getByText("55")).toBeInTheDocument(); // attack
  });

  it("al hacer click en 'Generar análisis IA' muestra loading y después el texto", async () => {
    const user = userEvent.setup();
    let resolveFetch: (value: Response) => void;
    const pending = new Promise<Response>((resolve) => {
      resolveFetch = resolve;
    });
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(pending));

    render(<PokemonCard pokemon={PIKACHU} />);

    const button = screen.getByRole("button", { name: /generar análisis ia/i });
    await user.click(button);

    expect(await screen.findByText(/generando análisis/i)).toBeInTheDocument();
    expect(button).toBeDisabled();

    resolveFetch!(
      new Response(JSON.stringify({ name: "pikachu", analysis: "Es rápido pero frágil." }), {
        status: 200,
      })
    );

    expect(await screen.findByText("Es rápido pero frágil.")).toBeInTheDocument();
  });
});
