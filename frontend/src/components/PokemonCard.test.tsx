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

// El análisis IA viaja como SSE (ver api/pokemonApi.ts streamAnalysis), no
// como un fetch de una sola respuesta — este helper arma un stream que la
// prueba controla a mano, chunk por chunk, para poder verificar el estado
// intermedio "streaming" y no solo el final.
function makeControlledSSEResponse() {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      controller = c;
    },
  });
  return {
    response: new Response(stream, {
      status: 200,
      headers: { "Content-Type": "text/event-stream" },
    }),
    push(delta: string) {
      controller.enqueue(encoder.encode(`data: ${JSON.stringify({ delta })}\n\n`));
    },
    done() {
      controller.enqueue(encoder.encode("data: [DONE]\n\n"));
      controller.close();
    },
  };
}

describe("PokemonCard", () => {
  it("muestra nombre, tipos, stats y habilidades del Pokémon", () => {
    render(<PokemonCard pokemon={PIKACHU} />);

    expect(screen.getByText("pikachu", { exact: false })).toBeInTheDocument();
    expect(screen.getByText("electric")).toBeInTheDocument();
    expect(screen.getByText("static")).toBeInTheDocument();
    expect(screen.getByText("55")).toBeInTheDocument(); // attack
  });

  it("al hacer click en 'Generar análisis IA' muestra loading, después texto parcial en streaming, y el texto final", async () => {
    const user = userEvent.setup();
    const sse = makeControlledSSEResponse();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(sse.response));

    render(<PokemonCard pokemon={PIKACHU} />);

    const button = screen.getByRole("button", { name: /generar análisis ia/i });
    await user.click(button);

    expect(await screen.findByText(/generando análisis/i)).toBeInTheDocument();
    expect(button).toBeDisabled();

    sse.push("Es rápido");
    expect(await screen.findByText("Es rápido", { exact: false })).toBeInTheDocument();
    expect(button).toBeDisabled(); // sigue en streaming, no se puede volver a disparar

    sse.push(" pero frágil.");
    sse.done();

    expect(await screen.findByText("Es rápido pero frágil.")).toBeInTheDocument();
    expect(button).not.toBeDisabled();
  });
});
