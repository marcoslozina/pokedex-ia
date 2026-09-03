export interface PokemonStats {
  hp: number;
  attack: number;
  defense: number;
  special_attack: number;
  special_defense: number;
  speed: number;
}

export interface Pokemon {
  id: number;
  name: string;
  sprite: string | null;
  types: string[];
  abilities: string[];
  stats: PokemonStats;
}

export interface StructuredAnalysis {
  resumen: string;
  rol_competitivo: string;
  curiosidad: string;
}
