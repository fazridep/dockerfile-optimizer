class DockerInstruction:
    def __init__(self, id, command, volatility, exec_time=1.0):
        self.id = id                      # ID instruksi
        self.command = command            # Teks perintah Docker
        self.volatility = volatility      # Indeks Volatilitas (V) -> 0.0 s/d 1.0
        self.exec_time = exec_time        # Estimasi waktu komputasi (E) dalam detik
        self.children = []                # Node yang bergantung pada node ini
        self.in_degree = 0                # Jumlah dependensi yang belum terpenuhi

    def add_dependency_to(self, child_node):
        self.children.append(child_node)
        child_node.in_degree += 1

    def __repr__(self):
        return f"[{self.volatility:.1f} | {self.exec_time:4.1f}s] {self.command}"


def optimize_dockerfile(instructions_graph):
    optimized_dockerfile = []
    
    # 1. Kumpulkan semua instruksi awal yang bebas dependensi (in_degree == 0)
    ready_pool = [inst for inst in instructions_graph if inst.in_degree == 0]
    
    while ready_pool:
        # 2. TERAPKAN STRATEGI GREEDY
        # Prioritas 1: Volatilitas terkecil (Ascending) -> paling statis di atas
        # Prioritas 2 (Tie-breaker): Waktu eksekusi terlama (Descending) -> amankan layer berat
        ready_pool.sort(key=lambda x: (x.volatility, -x.exec_time))
        
        # 3. Ambil instruksi paling optimal (index ke-0)
        best_instruction = ready_pool.pop(0)
        optimized_dockerfile.append(best_instruction)
        
        # 4. Hapus node ini dari graf virtual, dan bebaskan children-nya
        for child in best_instruction.children:
            child.in_degree -= 1
            # Jika child sudah tidak terikat dependensi apapun, masukkan ke antrean
            if child.in_degree == 0:
                ready_pool.append(child)
                
    # 5. Validasi Deadlock / Siklus
    if len(optimized_dockerfile) != len(instructions_graph):
        raise Exception("Gagal! Terdapat siklus (circular dependency) pada struktur graf.")
        
    return optimized_dockerfile


if __name__ == "__main__":
    # 1. Definisikan Node (Instruksi)
    n1 = DockerInstruction("1", "FROM node:18-alpine", volatility=0.0, exec_time=5.0)
    n2 = DockerInstruction("2", "WORKDIR /app", volatility=0.0, exec_time=0.1)
    n3 = DockerInstruction("3", "COPY package.json .", volatility=0.1, exec_time=0.5)
    n4 = DockerInstruction("4", "RUN npm install", volatility=0.2, exec_time=60.0) # Proses berat
    n5 = DockerInstruction("5", "COPY . .", volatility=0.9, exec_time=2.0) # Sering berubah
    n6 = DockerInstruction("6", "RUN npm run build", volatility=0.8, exec_time=30.0)
    n7 = DockerInstruction("7", "EXPOSE 3000", volatility=0.0, exec_time=0.1)
    n8 = DockerInstruction("8", "CMD [\"npm\", \"start\"]", volatility=0.0, exec_time=0.1)

    # 2. Bangun Ketergantungan Graf (DAG Edges)
    # Aturan dasar: Semua butuh Base Image dan Workdir
    n1.add_dependency_to(n2)
    
    n2.add_dependency_to(n3) # COPY package.json butuh WORKDIR
    n2.add_dependency_to(n5) # COPY . . butuh WORKDIR
    n2.add_dependency_to(n7) # EXPOSE diasumsikan butuh base setup selesai
    
    n3.add_dependency_to(n4) # npm install mutlak butuh package.json
    
    n4.add_dependency_to(n6) # build mutlak butuh npm install selesai
    n5.add_dependency_to(n6) # build mutlak butuh source code (COPY . .) selesai
    
    n6.add_dependency_to(n8) # CMD jalan setelah build selesai

    daftar_instruksi = [n1, n2, n3, n4, n5, n6, n7, n8]

    # 3. Eksekusi Algoritma
    hasil_optimasi = optimize_dockerfile(daftar_instruksi)

    # 4. Tampilkan Hasil
    print("HASIL OPTIMASI DOCKERFILE DENGAN GREEDY")
    print("[Volatilitas | Waktu] Perintah")
    print("-" * 50)
    for inst in hasil_optimasi:
        print(inst)