// Dos tipos de error separados a propósito: un 404 es "no existe ese Pokémon"
// (error de producto, se muestra distinto en la UI), un NetworkError es
// "el backend no respondió" (error técnico). Mezclarlos en un solo Error
// obligaría a la UI a parsear mensajes de texto para distinguirlos.

export class PokemonNotFoundError extends Error {
  constructor(name: string) {
    super(`Pokemon '${name}' not found`);
    this.name = "PokemonNotFoundError";
  }
}

export class NetworkError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "NetworkError";
  }
}
