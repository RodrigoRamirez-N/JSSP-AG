## Grid Search de Parámetros GA - Guía de Uso

### 📋 Resumen
Sistema automático que:
- **Genera 432 configuraciones** de parámetros GA (grid search exhaustivo)
- **Ejecuta cada configuración** con 10 runs en paralelo (5 workers)
- **Guarda resultados** en JSON + CSV para análisis posterior
- **Identifica la mejor configuración** balanceando optimización + estabilidad

---

## 🚀 Paso 1: Iniciar Grid Search

```bash
python run_parameter_sweep.py
```

**Con directorio personalizado (opcional):**
```bash
python run_parameter_sweep.py --output-dir mi_sweep_results
```

### ¿Qué hace?
1. Genera 432 combinaciones de parámetros
2. Ejecuta secuencialmente: `main.py batch --runs 10 --workers 5 [params]`
3. Guarda cada resultado en JSON con metadatos
4. Al final: genera CSV resumen

**Duración estimada:** ~48h para 432 configuraciones × 10 runs

**Salida:**
```
grid_sweep_results/
├── results/
│   ├── config_0000.json
│   ├── config_0001.json
│   └── ... (432 archivos)
├── sweep_results.csv        ← Resumen plano para análisis rápido
├── sweep_metadata.json      ← Definición del grid + stats
└── sweep_log.txt            ← Log de ejecución
```

---

## 📊 Paso 2: Analizar Resultados

**Después de que termine el sweep (cuando todas las 432 configs terminen):**

```bash
python analyze_sweep_results.py
```

### ¿Qué hace?
1. Lee todos los `config_*.json`
2. Calcula métricas por configuración:
   - **best_makespan**: Mejor makespan encontrado en los 10 runs
   - **avg_makespan**: Promedio de makespan entre los 10 runs
   - **std_makespan**: Desviación estándar (variabilidad)
   - **stability_score**: Métrica 0-1 (1 = muy estable)
3. Genera rankings por:
   - **Optimización pura**: Mejor makespan
   - **Robustez**: Mejor estabilidad
   - **Balance**: Mejor combo (makespan bajo + estable)
4. Imprime TOP 5 en cada categoría

**Salida:**
```
grid_sweep_results/
├── analysis.csv             ← AQUÍ: Rankings + todas las métricas
└── (otros archivos previos)
```

---

## 📈 Interpretando Resultados

### En `sweep_results.csv` (después del sweep):
| Columna | Significado |
|---------|------------|
| `config_index` | ID de la configuración (0-431) |
| `pmx_min`, `pmx_max` | Rango de crossover PMX |
| `mutation_min`, `mutation_max` | Rango de mutación |
| `elitism_rate` | % población que pasa sin cambios |
| `tournament_size` | Individuos en selección por torneo |
| `perturb_prob` | Probabilidad de ruido en evaluación |
| `perturb_max_penalty` | Penalización máxima de ruido |
| `best_makespan` | Mejor resultado de los 10 runs |
| `avg_makespan` | Promedio de los 10 runs |
| `std_makespan` | Variabilidad entre runs |
| `duration_sec` | Tiempo de ejecución |
| `status` | "success" o "failed" |

### En `analysis.csv` (después del análisis):
**Todo lo anterior PLUS:**
| Columna | Significado |
|---------|------------|
| `min_from_runs` | Makespan mínimo de los 10 runs |
| `max_from_runs` | Makespan máximo de los 10 runs |
| `stability_score` | Score 0-1: `1 / (1 + CV)` donde CV = std/mean |
| `rank_by_makespan` | Ranking 1-432 por optimización pura |
| `rank_by_stability` | Ranking 1-432 por robustez |
| `rank_by_balance` | Ranking 1-432 por balance |

**Interpretación de `stability_score`:**
- `0.95-1.0`: Extremadamente estable (recomendado)
- `0.85-0.95`: Muy estable
- `0.70-0.85`: Razonablemente estable
- `<0.70`: Inestable (evitar si buscas robustez)

---

## 🎯 Grid Explorado

**432 combinaciones cubriendo:**

| Parámetro | Valores |
|-----------|---------|
| `pmx_rate_range` | (0.5,0.8), (0.6,0.85), (0.6,0.9), (0.7,0.95) |
| `mutation_rate_range` | (0.05,0.15), (0.10,0.20), (0.15,0.25) |
| `elitism_rate` | 0.03, 0.05, 0.10 |
| `tournament_size` | 3, 5, 7 |
| `perturb_prob` | 0.0, 0.05 |
| `perturb_max_penalty` | 0, 2 |

---

## 🛠️ Troubleshooting

### Si el sweep se interrumpe
- El script NO tiene checkpointing integrado (no reanuda donde paró)
- Opciones:
  1. Reiniciar: se sobrescribirán los JSON antiguos (empezar de 0)
  2. Cambiar `--output-dir` a una carpeta nueva (mantener resultados parciales)
  3. Editar manualmente el script para saltar N primeras configs (advanzado)

### Si un config individual falla
- Se registra en `sweep_log.txt` como ❌
- El sweep continúa con el siguiente (no se detiene)
- Revisá el campo `error` en el JSON de esa config

### Si no aparecen JSONs en `results/`
- Verificá permisos de escritura en el directorio
- Verificá que `main.py batch` funciona manualmente primero:
  ```bash
  python main.py batch --runs 2 --workers 2
  ```

---

## 💾 Estructura Detallada de JSON por Config

Cada `config_XXXX.json` contiene:

```json
{
  "config_index": 0,
  "configuration": {
    "pmx_rate_range": [0.5, 0.8],
    "mutation_rate_range": [0.05, 0.15],
    "elitism_rate": 0.03,
    "tournament_size": 3,
    "perturb_prob": 0.0,
    "perturb_max_penalty": 0
  },
  "batch_settings": {
    "runs": 10,
    "workers": 5
  },
  "execution_log": {
    "timestamp": "2026-04-11T15:30:25.123456",
    "duration_seconds": 45.2,
    "status": "success",
    "error": null
  },
  "ga_result": {
    "best_result": { "best_makespan": 945.0, "best_sequence": "...", ... },
    "all_results": [
      { "best_makespan": 952.0, ... },
      { "best_makespan": 948.0, ... },
      ...
    ]
  }
}
```

---

## 📌 Tips para Decisión Final

**Si buscas MÍNIMO MAKESPAN:**
- Sort `analysis.csv` por `rank_by_makespan` (Rank 1)
- Acepta mayor variabilidad si el promedio es muy bajo

**Si buscas CONSISTENCIA (recomendado para producción):**
- Sort por `rank_by_stability` (Rank 1)
- Acepta makespan ligeramente mayor pero garantiza reproducibilidad

**Si buscas BALANCE (recomendado general):**
- Sort por `rank_by_balance` (Rank 1)
- Sweet spot entre optimización + robustez

---

## 📞 Outputs Post-Sweep

Después de completar ambos pasos, tendrás:

1. **JSONs individuales** (`grid_sweep_results/results/config_*.json`)
   - Para drill-down en una configuración específica
   - Incluyen history de convergencia si se solicitó

2. **sweep_results.csv**
   - Vista rápida de todas las 432 configs
   - Importable a Excel/Pandas para gráficos

3. **analysis.csv**
   - Rankings por criterios múltiples
   - Recomendado para tomar decisión final

4. **sweep_metadata.json**
   - Reproducibilidad: definición exacta del grid
   - Timestamps para tracking

---

## ✅ Checklist

- [ ] Archivos creados: `run_parameter_sweep.py`, `analyze_sweep_results.py`
- [ ] Ejecutar sweep: `python run_parameter_sweep.py`
- [ ] Esperar ~48h a que termine
- [ ] Revisar logs: `grid_sweep_results/sweep_log.txt`
- [ ] Ejecutar análisis: `python analyze_sweep_results.py`
- [ ] Abrir `grid_sweep_results/analysis.csv` en Excel/Pandas
- [ ] Seleccionar mejor configuración según criterios (best_rank, stability, etc)
