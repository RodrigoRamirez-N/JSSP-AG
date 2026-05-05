import math
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

import numpy as np

try:  # Prefer package-relative import when executed as module
    from .decode import (
        generate_random_sequence_matrix,
        map_and_evaluate_sequence,
        m_matrix as DEFAULT_M_MATRIX,
        t_matrix as DEFAULT_T_MATRIX,
    )
except ImportError:  # Fallback for direct script execution
    import decode  # type: ignore

    generate_random_sequence_matrix = decode.generate_random_sequence_matrix
    map_and_evaluate_sequence = decode.map_and_evaluate_sequence
    DEFAULT_M_MATRIX = decode.m_matrix
    DEFAULT_T_MATRIX = decode.t_matrix


def evaluate_sequence(seq: np.ndarray, m_matrix: np.ndarray, t_matrix: np.ndarray) -> float:
    """Deprecated wrapper preserved for backward-compatibility (no perturbación)."""
    _, makespan = map_and_evaluate_sequence(seq, m_matrix, t_matrix)
    return float(makespan)


def evaluate_sequence_with_perturbation(
    seq: np.ndarray,
    m_matrix: np.ndarray,
    t_matrix: np.ndarray,
    rng: np.random.Generator,
    perturb_prob: float,
    perturb_max_penalty: int,
) -> float:
    """Evaluates makespan applying, con cierta probabilidad, una penalización a una operación."""

    t_eff = t_matrix
    if perturb_prob > 0.0 and perturb_max_penalty > 0 and rng.random() < perturb_prob:
        num_jobs, ops_per_job = t_matrix.shape
        job = int(rng.integers(0, num_jobs))
        op = int(rng.integers(0, ops_per_job))
        penalty = int(rng.integers(1, perturb_max_penalty + 1))
        t_eff = t_matrix.copy()
        t_eff[job, op] += penalty

    _, makespan = map_and_evaluate_sequence(seq, m_matrix, t_eff)
    return float(makespan)


def tournament_select(fitness: np.ndarray, tournament_size: int, rng: np.random.Generator) -> int:
    """Index of the best individual among a random tournament."""
    contenders = rng.integers(0, fitness.size, size=tournament_size)
    best_local = contenders[np.argmin(fitness[contenders])]
    return int(best_local)


def ppx_crossover(
    parent1: np.ndarray,
    parent2: np.ndarray,
    rng: np.random.Generator,
    num_jobs: int,
) -> np.ndarray:
    """Precedence Preservative Crossover (PPX) para cromosomas con genes repetidos.

    Recorre ambos padres en orden, eligiendo en cada paso de cuál padre tomar el siguiente gen
    (prob 0.5). Solo coloca el gen si aún no se completó la cuota de ese job (cuotas definidas
    por los conteos en parent1). Si un padre ya no tiene genes válidos, usa el otro.
    """

    length = parent1.size
    desired_counts = np.zeros(num_jobs, dtype=int)
    for gene in parent1:
        desired_counts[gene] += 1

    current_counts = np.zeros(num_jobs, dtype=int)
    child = np.empty(length, dtype=int)

    idx1 = 0
    idx2 = 0

    def next_available(parent: np.ndarray, start_idx: int) -> Tuple[Optional[int], int]:
        idx = start_idx
        while idx < length:
            gene = int(parent[idx])
            if current_counts[gene] < desired_counts[gene]:
                return gene, idx + 1
            idx += 1
        return None, idx

    for pos in range(length):
        take_from_p1 = rng.random() < 0.5

        gene = None
        if take_from_p1:
            gene, idx1 = next_available(parent1, idx1)
            if gene is None:
                gene, idx2 = next_available(parent2, idx2)
        else:
            gene, idx2 = next_available(parent2, idx2)
            if gene is None:
                gene, idx1 = next_available(parent1, idx1)

        if gene is None:
            # Fallback: tomar cualquier job con cuota pendiente.
            for j, need in enumerate(desired_counts - current_counts):
                if need > 0:
                    gene = j
                    break

        child[pos] = gene
        current_counts[gene] += 1

    return child


def mutate_swap(seq: np.ndarray, mutation_rate: float, rng: np.random.Generator) -> np.ndarray:
    """Swap two positions if rate triggers; avoid no-op swaps."""
    if rng.random() >= mutation_rate:
        return seq.copy()

    length = seq.size
    for _ in range(5):  # a few attempts to find a useful swap
        i, j = rng.integers(0, length, size=2)
        if i != j and seq[i] != seq[j]:
            child = seq.copy()
            child[i], child[j] = child[j], child[i]
            return child

    return seq.copy()


def run_ga(
    pop_size: int = 1000,
    generations: int = 100,
    pmx_rate_range: Tuple[float, float] = (0.6, 0.9),
    mutation_rate_range: Tuple[float, float] = (0.05, 0.2),
    elitism_rate: float = 0.05,
    tournament_size: int = 5,
    perturb_prob: float = 0.0,
    perturb_max_penalty: int = 0,
    seed: Optional[int] = None,
    m_matrix: Optional[np.ndarray] = None,
    t_matrix: Optional[np.ndarray] = None,
    return_history: bool = False,
    return_schedule: bool = False,
) -> Dict[str, object]:
    """Execute a GA with PPX crossover and swap mutation for JSSP job sequences.

    Returns a dict with best_makespan, best_sequence, optional history and schedule.
    """

    m_mat = np.asarray(m_matrix) if m_matrix is not None else DEFAULT_M_MATRIX
    t_mat = np.asarray(t_matrix) if t_matrix is not None else DEFAULT_T_MATRIX

    num_jobs, ops_per_job = m_mat.shape
    rng = np.random.default_rng(seed)

    population = generate_random_sequence_matrix(pop_size, num_jobs, ops_per_job)
    fitness = np.array(
        [
            evaluate_sequence_with_perturbation(seq, m_mat, t_mat, rng, perturb_prob, perturb_max_penalty)
            for seq in population
        ]
    )

    best_idx = int(np.argmin(fitness))
    best_seq = population[best_idx].copy()
    best_fit = float(fitness[best_idx])

    history = []
    if return_history:
        history.append((0, best_fit))

    for gen in range(1, generations + 1):
        elite_count = max(1, int(math.ceil(elitism_rate * pop_size)))
        sorted_idx = np.argsort(fitness)

        new_population: List[np.ndarray] = [population[i].copy() for i in sorted_idx[:elite_count]]
        new_fitness: List[float] = [float(fitness[i]) for i in sorted_idx[:elite_count]]

        while len(new_population) < pop_size:
            p1 = population[tournament_select(fitness, tournament_size, rng)]
            p2 = population[tournament_select(fitness, tournament_size, rng)]

            pmx_rate = rng.uniform(*pmx_rate_range)
            if rng.random() < pmx_rate:
                child = ppx_crossover(p1, p2, rng, num_jobs)
            else:
                child = p1.copy()

            mutation_rate = rng.uniform(*mutation_rate_range)
            child = mutate_swap(child, mutation_rate, rng)

            child_fit = evaluate_sequence_with_perturbation(
                child, m_mat, t_mat, rng, perturb_prob, perturb_max_penalty
            )
            new_population.append(child)
            new_fitness.append(child_fit)

        population = np.array(new_population, dtype=int)
        fitness = np.array(new_fitness, dtype=float)

        best_idx = int(np.argmin(fitness))
        if fitness[best_idx] < best_fit:
            best_fit = float(fitness[best_idx])
            best_seq = population[best_idx].copy()

        if return_history:
            history.append((gen, best_fit))

    best_schedule = None
    if return_schedule:
        best_schedule, _ = map_and_evaluate_sequence(best_seq, m_mat, t_mat)

    return {
        "best_makespan": best_fit,
        "best_sequence": best_seq,
        "history": history if return_history else None,
        "best_schedule": best_schedule,
    }


def _run_ga_single(seed: Optional[int], ga_kwargs: Dict[str, object]) -> Dict[str, object]:
    """Wrapper para ejecutar GA en procesos paralelos."""

    # Evitar que el seed llegue duplicado en kwargs
    ga_kwargs = {k: v for k, v in ga_kwargs.items() if k != "seed"}
    return run_ga(seed=seed, **ga_kwargs)


def run_ga_batch_parallel(
    runs: int,
    workers: Optional[int] = None,
    base_seed: Optional[int] = None,
    **ga_kwargs: object,
) -> Dict[str, object]:
    """Ejecuta múltiples corridas GA en paralelo y devuelve el mejor resultado y la lista completa.

    Paraleliza a nivel de corridas independientes (no intra-GA), ideal para pop_size=1000, generations=100.
    """

    if runs <= 0:
        raise ValueError("runs debe ser positivo")

    seed_seq = np.random.SeedSequence(base_seed)
    child_seeds = [int(s.generate_state(1)[0]) for s in seed_seq.spawn(runs)]

    results: List[Dict[str, object]] = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        future_to_seed = {
            executor.submit(_run_ga_single, seed, ga_kwargs): seed for seed in child_seeds
        }
        for future in as_completed(future_to_seed):
            results.append(future.result())

    best_idx = int(np.argmin([r["best_makespan"] for r in results]))
    best_result = results[best_idx]

    return {"best_result": best_result, "all_results": results}


def _demo_run() -> None:
    """Quick demo with default params."""
    result = run_ga()
    print(f"Mejor makespan: {result['best_makespan']}")
    print(f"Secuencia: {result['best_sequence']}")


if __name__ == "__main__":
    _demo_run()
