import type { Pokemon } from "../types/pokemon";
import { useAnalysis } from "../hooks/useAnalysis";

interface Props {
  pokemon: Pokemon;
}

const MAX_STAT = 200; // tope visual razonable para stats base de Pokémon

export function PokemonCard({ pokemon }: Props) {
  const { analysis, status, errorMessage, generate } = useAnalysis(pokemon.name);

  return (
    <article className="pokemon-card">
      <header>
        {pokemon.sprite && (
          <img src={pokemon.sprite} alt={pokemon.name} width={96} height={96} />
        )}
        <h2>
          {pokemon.name} <small>#{pokemon.id}</small>
        </h2>
      </header>

      <ul className="badges" aria-label="tipos">
        {pokemon.types.map((type) => (
          <li key={type} className="badge">
            {type}
          </li>
        ))}
      </ul>

      <dl className="stats">
        {Object.entries(pokemon.stats).map(([stat, value]) => (
          <div key={stat} className="stat-row">
            <dt>{stat.replace("_", " ")}</dt>
            <dd>
              <div className="stat-bar-track">
                <div
                  className="stat-bar-fill"
                  style={{ width: `${Math.min(100, (value / MAX_STAT) * 100)}%` }}
                />
              </div>
              <span>{value}</span>
            </dd>
          </div>
        ))}
      </dl>

      <ul aria-label="habilidades">
        {pokemon.abilities.map((ability) => (
          <li key={ability}>{ability}</li>
        ))}
      </ul>

      <button onClick={generate} disabled={status === "loading" || status === "streaming"}>
        {status === "loading" ? "Generando análisis..." : "Generar análisis IA"}
      </button>

      {status === "error" && <p role="alert">{errorMessage}</p>}
      {(status === "streaming" || status === "success") && analysis && (
        <p className="analysis">
          {analysis}
          {status === "streaming" && <span className="analysis-cursor" aria-hidden="true" />}
        </p>
      )}
    </article>
  );
}
