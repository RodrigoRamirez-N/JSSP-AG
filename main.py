import argparse
import json
from pathlib import Path
from typing import Any, Dict

import numpy as np

from Data.benchmarks import get_benchmark
from Data.ga import run_ga, run_ga_batch_parallel


def run_single(args: argparse.Namespace) -> Dict[str, Any]:
    benchmark = get_benchmark(args.benchmark)
    result = run_ga(
        pop_size=args.pop_size,
        generations=args.generations,
        pmx_rate_range=(args.pmx_min, args.pmx_max),
        mutation_rate_range=(args.mut_min, args.mut_max),
        elitism_rate=args.elitism,
        tournament_size=args.tournament,
        perturb_prob=args.perturb_prob,
        perturb_max_penalty=args.perturb_max_penalty,
        m_matrix=benchmark["m_matrix"],
        t_matrix=benchmark["t_matrix"],
        seed=args.seed,
        return_history=args.history,
        return_schedule=args.schedule,
    )
    return result


def run_batch(args: argparse.Namespace) -> Dict[str, Any]:
    benchmark = get_benchmark(args.benchmark)
    result = run_ga_batch_parallel(
        runs=args.runs,
        workers=args.workers,
        base_seed=args.base_seed,
        pop_size=args.pop_size,
        generations=args.generations,
        pmx_rate_range=(args.pmx_min, args.pmx_max),
        mutation_rate_range=(args.mut_min, args.mut_max),
        elitism_rate=args.elitism,
        tournament_size=args.tournament,
        perturb_prob=args.perturb_prob,
        perturb_max_penalty=args.perturb_max_penalty,
        m_matrix=benchmark["m_matrix"],
        t_matrix=benchmark["t_matrix"],
        return_history=args.history,
    )
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Demo runner para GA JSSP")

    sub = parser.add_subparsers(dest="mode", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--pop-size", type=int, default=1000)
    common.add_argument("--generations", type=int, default=100)
    common.add_argument("--pmx-min", type=float, default=0.6)
    common.add_argument("--pmx-max", type=float, default=0.9)
    common.add_argument("--mut-min", type=float, default=0.05)
    common.add_argument("--mut-max", type=float, default=0.2)
    common.add_argument("--elitism", type=float, default=0.05)
    common.add_argument("--tournament", type=int, default=5)
    common.add_argument("--perturb-prob", type=float, default=0.0)
    common.add_argument("--perturb-max-penalty", type=int, default=0)
    common.add_argument(
        "--benchmark",
        type=str.lower,
        choices=["ft10", "ft20"],
        default="ft10",
        help="Benchmark a usar: ft10 o ft20",
    )
    common.add_argument("--history", action="store_true", help="Guardar mejores por generación")

    single = sub.add_parser("single", parents=[common], help="Una sola corrida GA")
    single.add_argument("--seed", type=int, default=None)
    single.add_argument("--schedule", action="store_true", help="Devolver schedule del mejor")

    batch = sub.add_parser("batch", parents=[common], help="Varias corridas en paralelo")
    batch.add_argument("--runs", type=int, default=4, help="Corridas totales")
    batch.add_argument("--workers", type=int, default=None, help="Procesos paralelos")
    batch.add_argument("--base-seed", type=int, default=None)

    parser.add_argument(
        "--out",
        type=Path,
        default=Path("ga_results.json"),
        help="Ruta para volcar el resultado en JSON (por defecto ga_results.json)",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.mode == "single":
        result = run_single(args)
    else:
        result = run_batch(args)

    compacted = _compact_sequences(result)
    args.out.write_text(json.dumps(compacted, indent=2, default=_serialize_np))
    print(f"Resultados guardados en {args.out.resolve()}")


def _serialize_np(obj: Any):
    if isinstance(obj, Path):
        return str(obj)
    if hasattr(obj, "tolist"):
        return obj.tolist()
    return obj


def _compact_sequences(obj: Any) -> Any:
    """Convierte listas de secuencias a strings en una sola línea para el JSON."""

    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if ("sequence" in k or "secuencia" in k) and isinstance(v, (list, np.ndarray)):
                seq_list = v.tolist() if hasattr(v, "tolist") else list(v)
                out[k] = ",".join(str(x) for x in seq_list)
            else:
                out[k] = _compact_sequences(v)
        return out

    if isinstance(obj, list):
        return [_compact_sequences(v) for v in obj]

    return obj


if __name__ == "__main__":
    main()
