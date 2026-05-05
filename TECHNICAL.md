# JSSP GA (FT10) — Documentación Técnica

## Datos base
- Instancia FT10 (10 jobs × 10 máquinas) definida en `Data/decode.py` y `Data/matrix.py` mediante `m_matrix` (secuencia de máquinas) y `t_matrix` (tiempos de proceso). No cambian durante la ejecución.
- El decodificador `map_and_evaluate_sequence` calcula el makespan respetando precedencia de operaciones y disponibilidad de máquinas.

## Algoritmo genético
- Archivo: `Data/ga.py`.
- Cromosoma: secuencia de 100 genes (cada job 0..9 aparece 10 veces); válido por construcción.
- Fitness: makespan devuelto por `map_and_evaluate_sequence`.
- Selección: torneo (tamaño configurable).
- Cruce: PPX (Precedence Preservative Crossover) adaptado a genes repetidos: fusiona padres en orden, eligiendo en cada paso de cuál padre tomar el siguiente gen y respetando las cuotas de aparición de cada job.
- Mutación: swap (intenta evitar swaps inútiles); tasa muestreada por individuo.
- Elitismo: conserva `ceil(elitism_rate * pop_size)` mejores.
- Perturbación (opcional): con probabilidad `perturb_prob` se selecciona un job y operación aleatoria y se suma una penalización aleatoria 1..`perturb_max_penalty` al tiempo de proceso para esa evaluación (no modifica `t_matrix`). Con prob=0 el comportamiento es el original.

### API principal
`run_ga(pop_size=1000, generations=100, pmx_rate_range=(0.6,0.9), mutation_rate_range=(0.05,0.2), elitism_rate=0.05, tournament_size=5, perturb_prob=0.0, perturb_max_penalty=0, seed=None, m_matrix=None, t_matrix=None, return_history=False, return_schedule=False)`
- Retorna dict: `best_makespan`, `best_sequence` (np.array), `history` (lista o None), `best_schedule` (o None).
- `seed`: fija la aleatoriedad (reproducible). `m_matrix`/`t_matrix` opcionales para otras instancias.

### Batch paralelo
`run_ga_batch_parallel(runs, workers=None, base_seed=None, **ga_kwargs)`
- Ejecuta corridas independientes en procesos paralelos (no paraleliza dentro del GA).
- Retorna dict: `best_result` (mejor de todas), `all_results` (lista de resultados de cada corrida).
- `base_seed` genera seeds hijas reproducibles; si es None, las seeds serán aleatorias.

## CLI de prueba
- Archivo: `main.py`.
- Subcomandos:
  - `single`: una corrida GA.
  - `batch`: varias corridas en paralelo.
- Flags comunes: `--pop-size`, `--generations`, `--pmx-min`, `--pmx-max`, `--mut-min`, `--mut-max`, `--elitism`, `--tournament`, `--perturb-prob`, `--perturb-max-penalty`, `--history`.
- `single` añade `--seed`, `--schedule`.
- `batch` añade `--runs`, `--workers`, `--base-seed`.
- Salida: siempre se escribe JSON (por defecto `ga_results.json` o la ruta pasada con `--out`). Las secuencias se guardan como strings en una sola línea.

### Ejemplos
- Corrida única:
  - `./.venv/Scripts/python.exe main.py single --pop-size 1000 --generations 100 --perturb-prob 0.1 --perturb-max-penalty 20 --seed 1 --out resultado_single.json`
- Batch paralelo (4 workers, 12 corridas):
  - `./.venv/Scripts/python.exe main.py batch --runs 12 --workers 4 --pop-size 1000 --generations 100 --base-seed 123 --out resultados_batch.json`

## Semillas y reproducibilidad
- Mismo conjunto de parámetros + misma `seed` (o `base_seed` en batch) ⇒ misma trayectoria aleatoria y mismo resultado.
- Las matrices de datos no se ven afectadas por la semilla.

## Notas de implementación
- `decode.py` tiene bloque de prueba bajo `if __name__ == "__main__":` para evitar efectos al importar.
- PMX adaptado garantiza mantener las multiplicidades de jobs.
- Mutación intenta hasta 5 swaps para evitar no-ops; si no encuentra, retorna copia sin cambio.
