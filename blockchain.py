import hashlib
import json
import os
from datetime import datetime
from typing import Any, Optional

GENESIS_PREVIOUS_HASH = "0" * 64
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
DATE_FORMAT = "%Y-%m-%d"


class Block:
    """Merepresentasikan satu blok di dalam blockchain SertiChain.

    Setiap blok menyimpan satu data sertifikat digital beserta metadata kriptografinya.
    """

    def __init__(
        self,
        index: int,
        timestamp: str,
        data: dict[str, Any],
        previous_hash: str,
        nonce: int = 0,
        block_hash: Optional[str] = None,
    ) -> None:
        """Inisialisasi objek Block baru.

        Parameter:
        - index (int)         : Nomor urut blok dalam rantai (dimulai dari 0 untuk Genesis Block).
        - timestamp (str)     : Waktu pembuatan blok dalam format string yang mudah dibaca.
        - data (dict)         : Isi sertifikat (nama, nim, nama_sertifikat, tanggal_terbit, penerbit).
        - previous_hash (str) : Nilai hash SHA-256 dari blok sebelumnya (pengait antar blok).
        - nonce (int)         : Angka yang diubah-ubah saat proses Proof-of-Work (default: 0).
        - block_hash (str)    : Hash blok ini. Jika None (blok baru), akan dihitung otomatis.
        """
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce

        # Jika block_hash tidak diberikan (blok baru), hitung hash sekarang.
        # Jika dimuat dari file JSON, gunakan hash tersimpan agar keasliannya bisa diuji.
        self.hash = block_hash if block_hash is not None else self.calculate_hash()

    def calculate_hash(self) -> str:
        """Menghitung hash SHA-256 dari seluruh isi blok.

        Logika penting:
        1. Semua atribut penting blok (index, timestamp, data, previous_hash, nonce)
           digabungkan ke dalam satu dictionary.
        2. Dictionary diubah menjadi string JSON dengan `sort_keys=True`.
           Pengurutan key ini WAJIB dilakukan agar urutan properti JSON selalu konsisten
           meskipun data disimpan lalu dimuat ulang dari file. Jika berubah 1 karakter saja,
           hasil hash SHA-256 akan berubah total (Avalanche Effect).
        3. String JSON di-encode menjadi bytes (UTF-8), lalu di-hash menggunakan SHA-256
           dan dikembalikan dalam bentuk string heksadesimal 64 karakter.
        """
        block_content = {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
        }
        block_string = json.dumps(block_content, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(block_string.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        """Mengubah objek Block menjadi dictionary Python agar mudah disimpan ke JSON dan dikirim ke template."""
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, block_dict: dict[str, Any]) -> "Block":
        """Membuat kembali objek Block dari dictionary (saat membaca data dari file JSON)."""
        return cls(
            index=block_dict["index"],
            timestamp=block_dict["timestamp"],
            data=block_dict["data"],
            previous_hash=block_dict["previous_hash"],
            nonce=block_dict.get("nonce", 0),
            block_hash=block_dict["hash"],
        )


class Blockchain:
    """Mengelola keseluruhan rantai blok (chain), penyimpanan JSON, penambahan sertifikat
    dengan Proof-of-Work sederhana, validasi tiga lapis, serta simulasi serangan demo.
    """

    def __init__(self, data_file: str = "blockchain_data.json", difficulty: int = 2) -> None:
        """Inisialisasi Blockchain.

        Parameter:
        - data_file (str) : Nama/path file JSON untuk menyimpan rantai blok.
        - difficulty (int): Tingkat kesulitan Proof-of-Work (jumlah angka '0' di awal hash).
                            Nilai 2 dipilih agar proses mining cepat (< 0.1 detik) saat demo,
                            namun tetap memperlihatkan cara kerja nonce.
        """
        if difficulty < 0:
            raise ValueError("Difficulty tidak boleh bernilai negatif.")

        self.data_file = data_file
        self.difficulty = difficulty
        self.chain: list[Block] = []

        # Muat rantai dari file JSON jika sudah ada; jika belum ada, buat Genesis Block.
        self.load_chain()

    def create_genesis_block(self) -> None:
        """Membuat blok pertama dalam blockchain (Blok #0 / Genesis Block).

        Karena tidak ada blok sebelumnya, previous_hash diisi dengan 64 karakter nol.
        """
        now = datetime.now()
        genesis_data = {
            "nama": "System Genesis",
            "nim": "00000000",
            "nama_sertifikat": "Genesis Block — Inisialisasi Sistem SertiChain",
            "tanggal_terbit": now.strftime(DATE_FORMAT),
            "penerbit": "SertiChain Core",
        }
        genesis_block = Block(
            index=0,
            timestamp=now.strftime(TIMESTAMP_FORMAT),
            data=genesis_data,
            previous_hash=GENESIS_PREVIOUS_HASH,
            nonce=0,
        )
        self.proof_of_work(genesis_block)
        self.chain.append(genesis_block)
        self.save_chain()

    def get_latest_block(self) -> Block:
        """Mengembalikan blok terakhir yang ada di dalam rantai."""
        if not self.chain:
            raise ValueError("Rantai blockchain masih kosong.")
        return self.chain[-1]

    def proof_of_work(self, block: Block) -> str:
        """Simulasi algoritma Proof-of-Work (PoW) sederhana.

        Logika:
        - Sistem menuntut hash blok diawali oleh sejumlah angka '0' sesuai nilai `self.difficulty`
          (misalnya difficulty=2 berarti hash harus diawali "00...").
        - Karena hasil SHA-256 bersifat acak dan tidak bisa ditebak, program mencoba menaikkan
          nilai `nonce` satu per satu (0, 1, 2, ...) lalu menghitung ulang hash sampai memenuhi syarat.
        """
        target_prefix = "0" * self.difficulty
        block.nonce = 0
        computed_hash = block.calculate_hash()

        while not computed_hash.startswith(target_prefix):
            block.nonce += 1
            computed_hash = block.calculate_hash()

        block.hash = computed_hash
        return computed_hash

    def add_block(self, certificate_data: dict[str, Any]) -> Block:
        """Menambahkan blok baru berisi data sertifikat ke dalam blockchain.

        Langkah-langkah:
        1. Ambil blok terakhir untuk mendapatkan `index` dan `hash`-nya.
        2. Buat objek Block baru dengan `index = latest_block.index + 1`
           dan `previous_hash = latest_block.hash`.
        3. Jalankan Proof-of-Work untuk mencari `nonce` dan `hash` yang valid.
        4. Masukkan blok ke dalam rantai (`self.chain`) dan simpan ke file JSON.
        """
        latest_block = self.get_latest_block()
        new_block = Block(
            index=latest_block.index + 1,
            timestamp=datetime.now().strftime(TIMESTAMP_FORMAT),
            data=certificate_data,
            previous_hash=latest_block.hash,
        )
        self.proof_of_work(new_block)
        self.chain.append(new_block)
        self.save_chain()
        return new_block

    @staticmethod
    def _validation_result(
        valid: bool,
        message: str,
        invalid_block_index: Optional[int],
        reason: str,
    ) -> dict[str, Any]:
        """Menyusun struktur hasil validasi yang konsisten untuk API dan tampilan UI."""
        return {
            "valid": valid,
            "message": message,
            "invalid_block_index": invalid_block_index,
            "reason": reason,
        }

    def _validate_block_integrity(self, block: Block, target_prefix: str) -> Optional[dict[str, Any]]:
        """Memeriksa Hash Check (lapis 1) dan PoW Target Check (lapis 2) pada satu blok."""
        recalculated_hash = block.calculate_hash()
        if block.hash != recalculated_hash:
            return self._validation_result(
                valid=False,
                message=f"TIDAK VALID, terdeteksi perubahan pada blok nomor {block.index}",
                invalid_block_index=block.index,
                reason=(
                    f"Hash tersimpan ({block.hash[:12]}...) tidak cocok dengan "
                    f"hash hasil perhitungan ulang ({recalculated_hash[:12]}...). "
                    f"Data pada Blok #{block.index} telah dimanipulasi!"
                ),
            )

        if not block.hash.startswith(target_prefix):
            return self._validation_result(
                valid=False,
                message=f"TIDAK VALID, terdeteksi perubahan pada blok nomor {block.index}",
                invalid_block_index=block.index,
                reason=(
                    f"Hash Blok #{block.index} ({block.hash[:12]}...) tidak memenuhi "
                    f"target Proof-of-Work awalan '{target_prefix}'."
                ),
            )

        return None

    def is_chain_valid(self) -> dict[str, Any]:
        """Memvalidasi integritas seluruh rantai blockchain dari blok pertama hingga terakhir.

        Algoritma validasi memeriksa TIGA hal krusial pada setiap blok:
        1. Integritas Data Blok (Hash Check):
           Membandingkan `block.hash` tersimpan dengan hasil `calculate_hash()`.
        2. Validitas Target Proof-of-Work (PoW Target Check):
           Memastikan `block.hash` diawali sejumlah nol sesuai `self.difficulty`.
        3. Integritas Keterkaitan Rantai (Linkage Check):
           Memastikan `current_block.previous_hash` sama persis dengan `previous_block.hash`.
        """
        if not self.chain:
            return self._validation_result(
                valid=False,
                message="TIDAK VALID, rantai blockchain kosong.",
                invalid_block_index=None,
                reason="Tidak ditemukan blok di dalam rantai.",
            )

        target_prefix = "0" * self.difficulty

        # Langkah 1: Periksa Hash Check & PoW Target Check pada Genesis Block (Blok #0)
        genesis_error = self._validate_block_integrity(self.chain[0], target_prefix)
        if genesis_error is not None:
            return genesis_error

        # Langkah 2: Periksa Hash Check, PoW Target Check, dan Linkage Check pada Blok #1..akhir
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]

            block_error = self._validate_block_integrity(current_block, target_prefix)
            if block_error is not None:
                return block_error

            if current_block.previous_hash != previous_block.hash:
                return self._validation_result(
                    valid=False,
                    message=f"TIDAK VALID, terdeteksi perubahan pada blok nomor {current_block.index}",
                    invalid_block_index=current_block.index,
                    reason=(
                        f"previous_hash pada Blok #{current_block.index} tidak cocok dengan "
                        f"hash milik Blok #{previous_block.index}. Rantai blok terputus!"
                    ),
                )

        return self._validation_result(
            valid=True,
            message="VALID",
            invalid_block_index=None,
            reason=f"Seluruh {len(self.chain)} blok terverifikasi utuh dan saling terhubung dengan aman.",
        )

    def tamper_block(self, index: int, updated_fields: dict[str, Any]) -> Block:
        """Fitur simulasi serangan (khusus demo): mengubah data blok tanpa menghitung ulang hash."""
        if index < 0 or index >= len(self.chain):
            raise IndexError(f"Blok dengan index {index} tidak ditemukan.")

        target_block = self.chain[index]
        for key, value in updated_fields.items():
            if key in target_block.data and value is not None:
                target_block.data[key] = value

        # Sengaja tidak memanggil calculate_hash() agar manipulasi terdeteksi saat validasi.
        self.save_chain()
        return target_block

    def save_chain(self) -> None:
        """Menyimpan seluruh daftar blok ke dalam file JSON lokal."""
        chain_data = [block.to_dict() for block in self.chain]
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(chain_data, f, indent=4, ensure_ascii=False)

    def load_chain(self) -> None:
        """Memuat rantai blockchain dari file JSON; buat Genesis Block jika file belum ada atau rusak."""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    chain_data = json.load(f)
                if chain_data:
                    self.chain = [Block.from_dict(item) for item in chain_data]
                    return
            except (json.JSONDecodeError, KeyError, TypeError):
                pass

        self.chain = []
        self.create_genesis_block()
