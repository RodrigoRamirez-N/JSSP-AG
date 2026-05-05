import numpy as np
from Data.benchmarks import get_benchmark

ft10 = get_benchmark("FT10")
m_matrix = ft10["m_matrix"]
t_matrix = ft10["t_matrix"]

# Compatibilidad con estructuras previas basadas en dict.
machine_seq_matrix = {idx: row.tolist() for idx, row in enumerate(m_matrix)}
time_process_matrix = {idx: row.tolist() for idx, row in enumerate(t_matrix)}

def generate_random_sequence(num_jobs, ops_per_job):
    seq = np.repeat(np.arange(num_jobs), ops_per_job)
    np.random.shuffle(seq)
    return seq

# genera una matriz de secuencias aleatorias
def generate_random_sequence_matrix(num_sequences, num_jobs, ops_per_job):
    return np.array([generate_random_sequence(num_jobs, ops_per_job) for _ in range(num_sequences)])

def map_and_evaluate_sequence(job_sequence, m_matrix, t_matrix):
    num_jobs = m_matrix.shape[0]
    num_machines = m_matrix.shape[1]
    
    # Contadores de qué operación le toca a cada trabajo
    counts = {job: 0 for job in range(num_jobs)}
    
    # Rastrear el tiempo real
    machine_free_time = {m: 0 for m in range(num_machines)} # Cuándo se libera la máquina
    job_free_time = {j: 0 for j in range(num_jobs)}         # Cuándo termina el trabajo actual
    
    mapped = []
    
    for job in job_sequence:
        job_int = int(job)
        op_idx = counts[job_int]
        
        # Obtenemos máquina y tiempo (usando op_idx, no macquina)
        machine = int(m_matrix[job_int][op_idx])
        time = int(t_matrix[job_int][op_idx])
        
        # El trabajo solo puede empezar cuando AMBOS (la máquina y el trabajo mismo) estén libres
        start_time = max(machine_free_time[machine], job_free_time[job_int])
        end_time = start_time + time
        
        # Actualizamos las disponibilidades
        machine_free_time[machine] = end_time
        job_free_time[job_int] = end_time
        
        mapped.append({
            "job": job_int,
            "aparicion": op_idx + 1,
            "maquina": machine,
            "tiempo_proceso": time,
            "tiempo_inicio": start_time,
            "tiempo_fin": end_time
        })
        
        counts[job_int] += 1
        
    # El Makespan real es el momento en que la ÚLTIMA máquina termina de trabajar
    makespan = max(machine_free_time.values())
    
    return mapped, makespan

if __name__ == "__main__":
    # Pequeña prueba manual al ejecutar este módulo directamente.
    sequences = generate_random_sequence_matrix(10, m_matrix.shape[0], m_matrix.shape[1])

    for seq in sequences:
        mapped_sequence, makespan_real = map_and_evaluate_sequence(seq, m_matrix, t_matrix)
        print(f"Secuencia: {seq}")
        print(f"MakeSpan Real: {makespan_real}")
