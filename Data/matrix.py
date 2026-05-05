import numpy as np

# Mapa maquinas: secuencia de maquinas para cada job
machine_seq_matrix ={
                    0: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 
                    1: [0, 2, 4, 9, 3, 1, 6, 5, 7, 8],
                    2: [1, 0, 3, 2, 8, 5, 7, 6, 9, 4],
                    3: [1, 2, 0, 4, 6, 8, 7, 3, 9, 5],
                    4: [2, 0, 1, 5, 3, 4, 8, 7, 9, 6],
                    5: [2, 1, 5, 3, 8, 9, 0, 6, 4, 7],
                    6: [3, 1, 2, 6, 0, 8, 9, 7, 5, 4],
                    7: [3, 0, 5, 9, 1, 8, 4, 7, 6, 2],
                    8: [4, 2, 0, 3, 6, 8, 1, 7, 5, 9],
                    9: [9, 8, 7, 6, 5, 4, 3, 1, 0, 2] 
                    }

#  mapa tiempos de proceso: job: tiempo de proceso en maquina i
time_process_matrix = {
                    0: [29, 78, 9, 36, 49, 11, 62, 56, 44, 21], 
                    1: [43, 90, 75, 11, 69, 28, 46, 46, 72, 30],
                    2: [91, 85, 39, 74, 90, 10, 12, 89, 45, 33],
                    3: [81, 95, 71, 99, 9, 52, 85, 98, 22, 43],
                    4: [14, 6, 22, 61, 26, 69, 21, 49, 72 ,53],
                    5: [84 ,2 ,52 ,95 ,48 ,72 ,47 ,65 ,6 ,25],
                    6: [46, 37, 61, 13, 32, 21, 32, 89, 30, 55],
                    7: [31, 86, 46, 74, 32, 88, 19, 48, 36, 79],
                    8: [76, 69, 76, 51, 85, 11, 40, 89, 26, 74],
                    9: [85, 13, 61, 7, 64, 76, 47, 52, 90, 45]
                    }

m_matrix = np.array(list(machine_seq_matrix.values()))
t_matrix = np.array(list(time_process_matrix.values()))

# ej: [3,1,3,4,5,2,1,1,2...] para el job 3, significa que se procesa en la maquina 0 por ser
# su primer aparicion en la secuencia, luego para el job 1 se procesa en la maquina 0 por ser su primera aparicion,
# luego para el job 3 se procesa en la maquina 1 por ser su segunda aparicion, luego para el job 4 se procesa en la maquina 0 por ser su primera aparicion, etc.
# Genera una secuencia aleatoria con apariciones balanceadas (cada job aparece
# tantas veces como operaciones tiene). Esto evita que un job aparezca más de lo
# que permite su secuencia de máquinas.
def generate_random_sequence(num_jobs, ops_per_job):
    seq = np.repeat(np.arange(num_jobs), ops_per_job)
    np.random.shuffle(seq)
    return seq
    
# Genera una secuencia random inicial
random_sequence_matrix = generate_random_sequence(m_matrix.shape[0], m_matrix.shape[1])
print("Secuencia random generada:")
print(random_sequence_matrix)

# Dado un arreglo de jobs (longitud hasta 100), devuelve la máquina y el tiempo
# que le toca a cada aparición del job, y el tiempo total acumulado de ese job.
def map_sequence(job_sequence, machine_seq_matrix, time_process_matrix):
    counts = {job: 0 for job in range(machine_seq_matrix.shape[0])}
    accum = {job: 0 for job in range(machine_seq_matrix.shape[0])}
    mapped = []
    for job in job_sequence:
        job_int = int(job)
        idx = counts[job_int]
        machine = machine_seq_matrix[job_int][idx]
        time = time_process_matrix[job_int][idx]
        accum[job_int] += int(time)
        mapped.append({
            "job": job_int,
            "aparicion": idx + 1,
            "maquina": int(machine),
            "tiempo": int(time),
            "tiempo_total_job": accum[job_int],
        })
        counts[job_int] += 1
    return mapped

# Mapea la secuencia random a máquinas y tiempos y muestra el resultado
job_sequence = random_sequence_matrix
mapped_sequence = map_sequence(job_sequence, m_matrix, t_matrix)
print("\nSecuencia mapeada (job, aparicion, maquina, tiempo, tiempo_total_job):")
for item in mapped_sequence:
    print(item)

# Calcula el makespan (máximo tiempo total entre todos los jobs)
def compute_makespan(mapped_sequence):
    return max(item["tiempo_total_job"] for item in mapped_sequence)

makespan = compute_makespan(mapped_sequence)
print(f"\nMakespan (tiempo máximo de finalización): {makespan}")