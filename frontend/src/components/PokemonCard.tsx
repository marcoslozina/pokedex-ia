import type { Pokemon } from "../types/pokemon";
import { useAnalysis } from "../hooks/useAnalysis";
import { useStructuredAnalysis } from "../hooks/useStructuredAnalysis";

interface Props {
  pokemon: Pokemon;
}

const MAX_STAT = 200; // tope visual razonable para stats base de Pokémon

export function PokemonCard({ pokemon }: Props) {
  const { analysis, status, errorMessage, generate } = useAnalysis(pokemon.name);
  const structured = useStructuredAnalysis(pokemon.name);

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

      <button onClick={structured.generate} disabled={structured.status === "loading"}>
        {structured.status === "loading" ? "Generando..." : "Ver análisis estructurado"}
      </button>

      {structured.status === "error" && <p role="alert">{structured.errorMessage}</p>}
      {structured.status === "success" && structured.analysis && (
        <dl className="structured-analysis">
          <dt>Resumen</dt>
          <dd>{structured.analysis.resumen}</dd>
          <dt>Rol competitivo</dt>
          <dd>{structured.analysis.rol_competitivo}</dd>
          <dt>Curiosidad</dt>
          <dd>{structured.analysis.curiosidad}</dd>
        </dl>
      )}
    </article>
  );
}
