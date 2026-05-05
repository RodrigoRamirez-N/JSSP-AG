"""
Grid search parameter sweep for JSSP-AG GA
Ejecuta todas las combinaciones de parámetros, guardando resultados en JSON + CSV final
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from itertools import product
from pathlib import Path
from typing import Any, Dict, List
import time

# Configuración del grid
GRID_CONFIG = {
    "pmx_rate_range": [
        (0.5, 0.8),
        (0.6, 0.85),
        (0.6, 0.9),
        (0.7, 0.95),
    ],
    "mutation_rate_range": [
        (0.05, 0.15),
        (0.1, 0.2),
        (0.15, 0.25),
    ],
    "elitism_rate": [0.03, 0.05, 0.10],
    "tournament_size": [3, 5, 7],
    "perturb_prob": [0.0, 0.05],
    "perturb_max_penalty": [0, 2],
}

BATCH_RUNS = 10
BATCH_WORKERS = 5


def generate_grid() -> List[Dict[str, Any]]:
    """Genera todas las combinaciones del grid."""
    keys = list(GRID_CONFIG.keys())
    values = list(GRID_CONFIG.values())
    
    combinations = []
    for combo in product(*values):
        config_dict = dict(zip(keys, combo))
        combinations.append(config_dict)
    
    return combinations


def build_command(config: Dict[str, Any], benchmark: str = "ft10", base_seed: int = 42) -> List[str]:
    """Construye comando de subprocess para una configuración."""
    pmx_min, pmx_max = config["pmx_rate_range"]
    mut_min, mut_max = config["mutation_rate_range"]
    
    cmd = [
        sys.executable,
        "main.py",
        "batch",
        "--runs", str(BATCH_RUNS),
        "--workers", str(BATCH_WORKERS),
        "--base-seed", str(base_seed),
        "--pop-size", "1000",
        "--generations", "100",
        "--pmx-min", str(pmx_min),
        "--pmx-max", str(pmx_max),
        "--mut-min", str(mut_min),
        "--mut-max", str(mut_max),
        "--elitism", str(config["elitism_rate"]),
        "--tournament", str(config["tournament_size"]),
        "--perturb-prob", str(config["perturb_prob"]),
        "--perturb-max-penalty", str(config["perturb_max_penalty"]),
        "--benchmark", benchmark,
        "--history",  # Incluir history para análisis de convergencia
    ]
    return cmd


def run_configuration(
    config: Dict[str, Any],
    config_index: int,
    benchmark: str,
    results_dir: Path,
) -> Dict[str, Any]:
    """
    Ejecuta una configuración individual.
    
    Retorna dict con:
    - success: bool
    - error: str | None
    - duration: float
    - ga_result: dict (si success=True)
    """
    start_time = time.time()
    
    cmd = build_command(config, benchmark=benchmark, base_seed=42 + config_index)
    
    try:
        # Ejecutar subprocess
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3600,  # 1 hora timeout por configuración
        )
        
        if result.returncode != 0:
            return {
                "success": False,
                "error": f"Process exited with code {result.returncode}\nStderr: {result.stderr}",
                "duration": time.time() - start_time,
            }
        
        # Parsear ga_results.json que main.py escribió
        ga_results_file = Path("ga_results.json")
        if not ga_results_file.exists():
            return {
                "success": False,
                "error": "main.py did not produce ga_results.json",
                "duration": time.time() - start_time,
            }
        
        with open(ga_results_file) as f:
            ga_result = json.load(f)
        
        return {
            "success": True,
            "ga_result": ga_result,
            "duration": time.time() - start_time,
            "stdout": result.stdout,
        }
    
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "Timeout (1 hour exceeded)",
            "duration": time.time() - start_time,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "duration": time.time() - start_time,
        }


def save_result_with_metadata(
    config: Dict[str, Any],
    config_index: int,
    execution_result: Dict[str, Any],
    results_dir: Path,
) -> None:
    """Guarda resultado con metadatos en JSON."""
    
    output = {
        "config_index": config_index,
        "configuration": {
            "pmx_rate_range": config["pmx_rate_range"],
            "mutation_rate_range": config["mutation_rate_range"],
            "elitism_rate": config["elitism_rate"],
            "tournament_size": config["tournament_size"],
            "perturb_prob": config["perturb_prob"],
            "perturb_max_penalty": config["perturb_max_penalty"],
        },
        "batch_settings": {
            "runs": BATCH_RUNS,
            "workers": BATCH_WORKERS,
        },
        "execution_log": {
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": execution_result["duration"],
            "status": "success" if execution_result["success"] else "failed",
            "error": execution_result.get("error"),
        },
        "ga_result": execution_result.get("ga_result"),
    }
    
    output_file = results_dir / f"config_{config_index:04d}.json"
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2, default=_serialize_np)


def _serialize_np(obj: Any) -> Any:
    """Serializar numpy arrays para JSON."""
    if hasattr(obj, "tolist"):
        return obj.tolist()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def run_sweep(output_dir: str, benchmark: str = "ft10") -> None:
    """Ejecuta grid search completo."""
    
    output_path = Path(output_dir)
    results_dir = output_path / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    
    # Generar grid
    configurations = generate_grid()
    total_configs = len(configurations)
    
    print(f"[START] Iniciando grid search con {total_configs} configuraciones")
    print(f"[BENCHMARK] {benchmark.upper()}")
    print(f"[DIR] Resultados en: {output_path.resolve()}\n")
    
    # Log inicial
    log_file = output_path / "sweep_log.txt"
    with open(log_file, "w") as log:
        log.write(f"Grid Search Log\n")
        log.write(f"Start: {datetime.now().isoformat()}\n")
        log.write(f"Total configurations: {total_configs}\n")
        log.write(f"Batch settings: {BATCH_RUNS} runs x {BATCH_WORKERS} workers\n")
        log.write("=" * 80 + "\n\n")
    
    # Ejecutar cada configuración
    results_summary = []
    
    for idx, config in enumerate(configurations, start=1):
        config_num = idx - 1
        
        print(f"[{idx:3d}/{total_configs}] Ejecutando config {config_num:04d}...", end=" ", flush=True)
        
        exec_result = run_configuration(config, config_num, benchmark, results_dir)
        save_result_with_metadata(config, config_num, exec_result, results_dir)
        
        # Resumen para CSV
        summary_row = {
            "config_index": config_num,
            "pmx_min": config["pmx_rate_range"][0],
            "pmx_max": config["pmx_rate_range"][1],
            "mutation_min": config["mutation_rate_range"][0],
            "mutation_max": config["mutation_rate_range"][1],
            "elitism_rate": config["elitism_rate"],
            "tournament_size": config["tournament_size"],
            "perturb_prob": config["perturb_prob"],
            "perturb_max_penalty": config["perturb_max_penalty"],
            "status": "success" if exec_result["success"] else "failed",
            "duration_sec": exec_result["duration"],
            "error": exec_result.get("error", ""),
        }
        
        # Agregar métricas GA si exitoso
        if exec_result["success"] and exec_result.get("ga_result"):
            ga_result = exec_result["ga_result"]
            if "best_result" in ga_result and "all_results" in ga_result:
                # Batch mode
                best_ms = ga_result["best_result"]["best_makespan"]
                all_ms = [r["best_makespan"] for r in ga_result["all_results"]]
                summary_row["best_makespan"] = best_ms
                summary_row["avg_makespan"] = sum(all_ms) / len(all_ms)
                summary_row["std_makespan"] = (
                    sum((x - summary_row["avg_makespan"]) ** 2 for x in all_ms) / len(all_ms)
                ) ** 0.5
            else:
                # Single mode (shouldn't happen)
                summary_row["best_makespan"] = ga_result.get("best_makespan")
        
        results_summary.append(summary_row)
        
        status_str = "[OK]" if exec_result["success"] else "[FAIL]"
        duration_str = f"{exec_result['duration']:.1f}s"
        print(f"{status_str} {duration_str}")
        
        # Log a archivo
        with open(log_file, "a") as log:
            log.write(f"Config {config_num:04d}: {status_str} ({duration_str})\n")
            if not exec_result["success"]:
                log.write(f"  Error: {exec_result.get('error')}\n")
    
    # Guardar CSV con resultados
    csv_file = output_path / "sweep_results.csv"
    if results_summary:
        import csv
        keys = results_summary[0].keys()
        with open(csv_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(results_summary)
        print(f"\n[OK] CSV guardado: {csv_file}")
    
    # Guardar metadata del sweep
    sweep_metadata = {
        "benchmark": benchmark.upper(),
        "grid_definition": GRID_CONFIG,
        "total_configurations": total_configs,
        "batch_settings": {
            "runs": BATCH_RUNS,
            "workers": BATCH_WORKERS,
        },
        "start_time": datetime.now().isoformat(),
        "total_duration_seconds": sum(r["duration_sec"] for r in results_summary),
        "completed": sum(1 for r in results_summary if r["status"] == "success"),
        "failed": sum(1 for r in results_summary if r["status"] == "failed"),
    }
    
    metadata_file = output_path / "sweep_metadata.json"
    with open(metadata_file, "w") as f:
        json.dump(sweep_metadata, f, indent=2)
    
    print(f"[OK] Metadata guardado: {metadata_file}")
    print(f"[OK] JSONs de configuracion en: {results_dir}")
    print(f"[OK] Log completo en: {log_file}\n")
    
    # Resumen final
    completed = sweep_metadata["completed"]
    total = sweep_metadata["total_configurations"]
    print(f"[DONE] Grid search completado: {completed}/{total} configuraciones exitosas")


def main():
    parser = argparse.ArgumentParser(description="Grid search de parámetros GA JSSP")
    parser.add_argument(
        "--benchmark",
        type=str.lower,
        choices=["ft10", "ft20"],
        default="ft10",
        help="Benchmark a usar: ft10 o ft20",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directorio para guardar resultados (default: ft10->grid_sweep_results, ft20->grid_sweep_results_ft20)",
    )
    
    args = parser.parse_args()
    
    try:
        default_output_dir = "grid_sweep_results_ft20" if args.benchmark == "ft20" else "grid_sweep_results"
        selected_output_dir = args.output_dir or default_output_dir
        run_sweep(output_dir=selected_output_dir, benchmark=args.benchmark)
    except KeyboardInterrupt:
        print("\n\n[WARN] Grid search interrumpido por usuario")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n[ERROR] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
