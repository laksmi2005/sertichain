# -*- coding: utf-8 -*-
"""benchmark_sertichain.py

Skrip pengujian mandiri untuk memverifikasi algoritma SertiChain secara terisolasi:
1. Pengujian deteksi manipulasi (tanpa re-hash, re-hash parsial dengan PoW, dan re-hash tanpa PoW).
2. Pengujian Avalanche Effect SHA-256 pada perubahan satu karakter.
3. Pengukuran performa Proof-of-Work (difficulty 1-4) dan skalabilitas is_chain_valid() (10-500 blok).
"""

import copy
import json
import os
import tempfile
import time

from blockchain import Block, Blockchain

DEMO_CERTS = [
    {
        "nama": "Dera Amelia",
        "nim": "H1D024002",
        "nama_sertifikat": "Pelatihan Keamanan Siber dan Kriptografi Dasar",
        "tanggal_terbit": "2026-12-04",
        "penerbit": "Jurusan Informatika Unsoed",
    },
    {
        "nama": "Putri Isnaini Laksita Utami",
        "nim": "H1D024078",
        "nama_sertifikat": "Workshop Pengembangan Aplikasi Blockchain Python",
        "tanggal_terbit": "2026-12-05",
        "penerbit": "Jurusan Informatika Unsoed",
    },
    {
        "nama": "Zainab Feizia",
        "nim": "H1D024097",
        "nama_sertifikat": "Sertifikasi Audit Integritas Data Digital",
        "tanggal_terbit": "2026-12-06",
        "penerbit": "Jurusan Informatika Unsoed",
    },
]


def hamming_bits(hex1: str, hex2: str) -> int:
    """Menghitung jumlah bit yang berbeda antara dua digest heksadesimal."""
    return bin(int(hex1, 16) ^ int(hex2, 16)).count("1")


def _clone_chain_in_dir(source_bc: Blockchain, data_file: str) -> Blockchain:
    """Menyalin rantai blok terisolasi ke berkas JSON sementara tanpa mengulang mining Genesis."""
    cloned_data = [copy.deepcopy(block.to_dict()) for block in source_bc.chain]
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(cloned_data, f)
    return Blockchain(data_file=data_file, difficulty=source_bc.difficulty)


def test_security_scenarios(tmpdir: str) -> Blockchain:
    """Menguji validasi normal dan tiga skenario manipulasi blok."""
    bc = Blockchain(data_file=os.path.join(tmpdir, "bench_chain.json"), difficulty=2)
    for cert in DEMO_CERTS:
        bc.add_block(copy.deepcopy(cert))

    print("[1] Validasi Normal (4 blok):", bc.is_chain_valid())

    # Skenario 1: Tamper Blok #1 tanpa menghitung ulang hash (simulasi UI /tamper)
    bc_s1 = _clone_chain_in_dir(bc, os.path.join(tmpdir, "s1.json"))
    bc_s1.tamper_block(1, {"nama": "Dera Amelia (Dimodifikasi)"})
    print("[2] Skenario 1 (Tanpa Re-Hash):", bc_s1.is_chain_valid())

    # Skenario 2: Eksperimen algoritmik Re-Hash Parsial dengan PoW pada Blok #1
    bc_s2 = _clone_chain_in_dir(bc, os.path.join(tmpdir, "s2.json"))
    bc_s2.chain[1].data["nama"] = "Dera Amelia (Dimodifikasi)"
    bc_s2.proof_of_work(bc_s2.chain[1])
    print("[3] Skenario 2 (Re-Hash Parsial + PoW):", bc_s2.is_chain_valid())

    # Skenario 3: Eksperimen algoritmik Re-Hash tanpa memenuhi target PoW
    bc_s3 = _clone_chain_in_dir(bc, os.path.join(tmpdir, "s3.json"))
    bc_s3.chain[1].data["nama"] = "Dera Amelia (Dimodifikasi)"
    bc_s3.chain[1].hash = bc_s3.chain[1].calculate_hash()
    print("[4] Skenario 3 (Re-Hash Tanpa PoW):", bc_s3.is_chain_valid())
    return bc


def test_avalanche_effect(base_block: Block) -> None:
    """Menguji sensitivitas SHA-256 terhadap perubahan satu karakter pada data blok."""
    base_hash = base_block.calculate_hash()
    perturbations = [
        ("Ubah 1 huruf nama", "nama", "Dera Amalia"),
        ("Ubah 1 digit NIM", "nim", "H1D024003"),
        ("Tambah 1 spasi sertifikat", "nama_sertifikat", DEMO_CERTS[0]["nama_sertifikat"] + " "),
        ("Ubah 1 digit tanggal", "tanggal_terbit", "2026-12-05"),
        ("Ubah 1 kapital penerbit", "penerbit", "Jurusan Informatika unsoed"),
    ]
    print("[5] Uji Avalanche Effect SHA-256:")
    for label, field, val in perturbations:
        modified_block = Block.from_dict(copy.deepcopy(base_block.to_dict()))
        modified_block.data[field] = val
        bits = hamming_bits(base_hash, modified_block.calculate_hash())
        print(f"    - {label}: {bits}/256 bit ({bits / 256.0 * 100.0:.2f}%)")


def benchmark_proof_of_work(tmpdir: str) -> None:
    """Mengukur jumlah iterasi nonce dan waktu eksekusi PoW untuk difficulty 1 hingga 4."""
    print("[6] Uji Performa Proof-of-Work:")
    for diff, trials in [(1, 10), (2, 10), (3, 10), (4, 3)]:
        nonces, times_ms = [], []
        bc_pow = Blockchain(data_file=os.path.join(tmpdir, f"pow_{diff}.json"), difficulty=diff)
        for trial_idx in range(trials):
            blk = Block(
                trial_idx + 1,
                "2026-12-10 10:00:00",
                DEMO_CERTS[0],
                bc_pow.get_latest_block().hash,
            )
            t0 = time.perf_counter()
            bc_pow.proof_of_work(blk)
            t1 = time.perf_counter()
            nonces.append(blk.nonce)
            times_ms.append((t1 - t0) * 1000.0)
        avg_nonce = sum(nonces) / len(nonces)
        avg_time = sum(times_ms) / len(times_ms)
        print(f"    - Difficulty {diff}: avg_nonce={avg_nonce:.2f}, avg_time={avg_time:.3f} ms")


def benchmark_validation_scalability(tmpdir: str) -> None:
    """Mengukur waktu validasi is_chain_valid() untuk panjang rantai 10 hingga 500 blok."""
    print("[7] Uji Skalabilitas Validasi is_chain_valid():")
    for n_blocks in [10, 50, 100, 250, 500]:
        scale_bc = Blockchain(data_file=os.path.join(tmpdir, f"scale_{n_blocks}.json"), difficulty=1)
        for idx in range(1, n_blocks):
            blk = Block(idx, "2026-12-10 10:00:00", DEMO_CERTS[0], scale_bc.chain[-1].hash)
            scale_bc.proof_of_work(blk)
            scale_bc.chain.append(blk)

        t_runs = []
        for _ in range(5):
            t0 = time.perf_counter()
            res = scale_bc.is_chain_valid()
            t1 = time.perf_counter()
            assert res["valid"] is True
            t_runs.append((t1 - t0) * 1000.0)
        print(f"    - {n_blocks} blok: avg={sum(t_runs) / len(t_runs):.3f} ms")


def run_benchmark() -> None:
    """Menjalankan seluruh rangkaian pengujian keamanan dan performa SertiChain."""
    with tempfile.TemporaryDirectory() as tmpdir:
        bc = test_security_scenarios(tmpdir)
        test_avalanche_effect(bc.chain[1])
        benchmark_proof_of_work(tmpdir)
        benchmark_validation_scalability(tmpdir)


if __name__ == "__main__":
    run_benchmark()
