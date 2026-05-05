"""
Análisis de resultados de grid search
Lee JSONs de configuración y genera rankings
"""

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List
import statistics


def load_sweep_results(results_dir: Path) -> List[Dict[str, Any]]:
    """Carga todos los config_*.json y extrae métricas."""
    
    config_files = sorted(results_dir.glob("config_*.json"))
    results = []
    
    for config_file in config_files:
        with open(config_file) as f:
            data = json.load(f)
        
        row = {
            "config_index": data["config_index"],
            "pmx_min": data["configuration"]["pmx_rate_range"][0],
            "pmx_max": data["configuration"]["pmx_rate_range"][1],
            "mutation_min": data["configuration"]["mutation_rate_range"][0],
            "mutation_max": data["configuration"]["mutation_rate_range"][1],
            "elitism_rate": data["configuration"]["elitism_rate"],
            "tournament_size": data["configuration"]["tournament_size"],
            "perturb_prob": data["configuration"]["perturb_prob"],
            "perturb_max_penalty": data["configuration"]["perturb_max_penalty"],
            "status": data["execution_log"]["status"],
            "duration_sec": data["execution_log"]["duration_seconds"],
        }
        
        # Extraer métricas GA
        ga_result = data.get("ga_result")
        if ga_result and data["execution_log"]["status"] == "success":
            if "best_result" in ga_result and "all_results" in ga_result:
                makespans = [r["best_makespan"] for r in ga_result["all_results"]]
                row["best_makespan"] = ga_result["best_result"]["best_makespan"]
                row["avg_makespan"] = statistics.mean(makespans)
                row["std_makespan"] = statistics.stdev(makespans) if len(makespans) > 1 else 0.0
                row["min_from_runs"] = min(makespans)
                row["max_from_runs"] = max(makespans)
                
                # Estabilidad: inverso del coeficiente de variación
                if row["avg_makespan"] > 0:
                    cv = row["std_makespan"] / row["avg_makespan"]
                    row["stability_score"] = 1 / (1 + cv)  # Score 0-1, mayor = más estable
                else:
                    row["stability_score"] = 0.0
        
        results.append(row)
    
    return results


def generate_analysis_csv(results: List[Dict[str, Any]], output_file: Path) -> None:
    """Genera CSV con rankings y análisis."""
    
    if not results:
        print("No results to analyze")
        return
    
    # Ordenar por makespan (mejor abajo)
    results_by_makespan = sorted(
        [r for r in results if r.get("status") == "success"],
        key=lambda x: x.get("best_makespan", float("inf"))
    )
    
    # Ordenar por estabilidad (mejor arriba)
    results_by_stability = sorted(
        [r for r in results if r.get("status") == "success"],
        key=lambda x: x.get("stability_score", 0),
        reverse=True
    )
    
    # Ordenar por balance: mejor makespan + mejor estabilidad
    results_by_balance = sorted(
        [r for r in results if r.get("status") == "success"],
        key=lambda x: (
            x.get("best_makespan", float("inf")) / 1000,  # Normalizar
            -x.get("stability_score", 0)  # Negativo para ordenar desc
        )
    )
    
    # Escribir CSV
    all_keys = list(results[0].keys())
    all_keys.extend(["rank_by_makespan", "rank_by_stability", "rank_by_balance"])
    
    with open(output_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=all_keys)
        writer.writeheader()
        
        for idx, r in enumerate(results_by_balance, 1):
            r["rank_by_balance"] = idx
        
        for idx, r in enumerate(results_by_makespan, 1):
            r["rank_by_makespan"] = idx
        
        for idx, r in enumerate(results_by_stability, 1):
            r["rank_by_stability"] = idx
        
        writer.writerows(results)
    
    print(f"\n[OK] CSV de analisis guardado: {output_file}")
    
    # Imprimir top 5 por cada criterio
    print("\n" + "=" * 80)
    print("TOP 5 - MEJOR MAKESPAN (Optimización)")
    print("=" * 80)
    for idx, r in enumerate(results_by_makespan[:5], 1):
        print(f"{idx}. Config {r['config_index']:04d}: makespan={r.get('best_makespan', 'N/A'):.1f} "
              f"(std={r.get('std_makespan', 0):.1f}, estabilidad={r.get('stability_score', 0):.3f})")
    
    print("\n" + "=" * 80)
    print("TOP 5 - MEJOR ESTABILIDAD (Robustez)")
    print("=" * 80)
    for idx, r in enumerate(results_by_stability[:5], 1):
        print(f"{idx}. Config {r['config_index']:04d}: estabilidad={r.get('stability_score', 0):.3f} "
              f"(makespan={r.get('best_makespan', 'N/A'):.1f}, std={r.get('std_makespan', 0):.1f})")
    
    print("\n" + "=" * 80)
    print("TOP 5 - MEJOR BALANCE (Optimización + Estabilidad)")
    print("=" * 80)
    for idx, r in enumerate(results_by_balance[:5], 1):
        print(f"{idx}. Config {r['config_index']:04d}: makespan={r.get('best_makespan', 'N/A'):.1f} "
              f"+ estabilidad={r.get('stability_score', 0):.3f}")
    
    print("\n" + "=" * 80)
    print(f"Total configs analizados: {len(results_by_balance)}")
    print(f"Exitosos: {len([r for r in results if r.get('status') == 'success'])}")
    print(f"Fallidos: {len([r for r in results if r.get('status') != 'success'])}")


def main():
    parser = argparse.ArgumentParser(description="Análisis de resultados de grid search")
    parser.add_argument(
        "--benchmark",
        type=str.lower,
        choices=["ft10", "ft20"],
        default="ft10",
        help="Benchmark para defaults de ruta",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=None,
        help="Directorio con config_*.json",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=None,
        help="CSV de salida",
    )
    
    args = parser.parse_args()

    default_root = Path("grid_sweep_results_ft20") if args.benchmark == "ft20" else Path("grid_sweep_results")
    if args.results_dir is None:
        args.results_dir = default_root / "results"
    if args.output_csv is None:
        args.output_csv = default_root / "analysis.csv"
    
    if not args.results_dir.exists():
        print(f"[ERROR] Directorio no encontrado: {args.results_dir}")
        return
    
    print(f"[LOAD] Cargando resultados desde: {args.results_dir}")
    results = load_sweep_results(args.results_dir)
    
    print(f"[OK] {len(results)} configuraciones cargadas")
    
    generate_analysis_csv(results, args.output_csv)


if __name__ == "__main__":
    main()
