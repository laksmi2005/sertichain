import os
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

from blockchain import Blockchain

CERTIFICATE_FIELDS = (
    "nama",
    "nim",
    "nama_sertifikat",
    "tanggal_terbit",
    "penerbit",
)

# Inisialisasi aplikasi Flask
app = Flask(__name__)

# Secret key untuk flash messages; dapat ditimpa via environment variable SECRET_KEY
app.secret_key = os.environ.get("SECRET_KEY", "sertichain-secret-key-untuk-tugas-kuliah")

# Path absolut file JSON agar konsisten dari direktori kerja mana pun app.py dijalankan
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "blockchain_data.json")

# Inisialisasi Blockchain dengan tingkat kesulitan Proof-of-Work = 2 (hash diawali "00")
blockchain = Blockchain(data_file=DATA_FILE, difficulty=2)


def _extract_certificate_form() -> dict[str, str]:
    """Mengambil dan membersihkan lima atribut sertifikat dari data form HTTP POST."""
    return {field: request.form.get(field, "").strip() for field in CERTIFICATE_FIELDS}


@app.route("/")
def index():
    """Halaman utama: menampilkan seluruh rantai blok dari Genesis Block hingga blok terbaru."""
    blockchain.load_chain()
    show_validation = request.args.get("validated") == "1"
    validation_result = blockchain.is_chain_valid() if show_validation else None

    return render_template(
        "index.html",
        chain=blockchain.chain,
        difficulty=blockchain.difficulty,
        validation_result=validation_result,
    )


@app.route("/validate", methods=["POST", "GET"])
def validate_chain():
    """Menjalankan validasi integritas tiga lapis dan menampilkan hasilnya di halaman utama."""
    blockchain.load_chain()
    validation_result = blockchain.is_chain_valid()
    return render_template(
        "index.html",
        chain=blockchain.chain,
        difficulty=blockchain.difficulty,
        validation_result=validation_result,
    )


@app.route("/issue", methods=["GET", "POST"])
def issue_certificate():
    """Halaman penerbitan sertifikat digital baru ke dalam blok blockchain."""
    today_iso = date.today().isoformat()
    if request.method != "POST":
        return render_template("issue.html", today=today_iso, form_data={})

    certificate_data = _extract_certificate_form()
    if not all(certificate_data.values()):
        flash("Semua kolom data sertifikat wajib diisi!", "error")
        return render_template("issue.html", today=today_iso, form_data=request.form)

    new_block = blockchain.add_block(certificate_data)
    flash(
        f"Sertifikat berhasil diterbitkan dan dicatat pada Blok #{new_block.index} "
        f"(Hash: {new_block.hash[:16]}...)",
        "success",
    )
    return redirect(url_for("index"))


@app.route("/tamper", methods=["GET", "POST"])
def tamper_certificate():
    """Halaman simulasi serangan untuk mengubah isi blok tanpa menghitung ulang hash."""
    if request.method != "POST":
        blocks_data = [block.to_dict() for block in blockchain.chain]
        return render_template("tamper.html", blocks=blocks_data)

    try:
        block_index = int(request.form.get("block_index", -1))
    except ValueError:
        flash("Nomor blok tidak valid.", "error")
        return redirect(url_for("tamper_certificate"))

    if block_index < 0 or block_index >= len(blockchain.chain):
        flash(f"Blok nomor {block_index} tidak ditemukan.", "error")
        return redirect(url_for("tamper_certificate"))

    updated_fields = _extract_certificate_form()
    blockchain.tamper_block(block_index, updated_fields)

    flash(
        f"Simulasi serangan berhasil! Data pada Blok #{block_index} telah diubah "
        "tanpa menghitung ulang hash. Silakan klik tombol 'Validasi Rantai' untuk menguji deteksi sistem.",
        "warning",
    )
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Gunakan port default 5050 karena port 5000 di Windows sering direservasi oleh Hyper-V/WinNAT.
    port = int(os.environ.get("PORT", 5050))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode, host="127.0.0.1", port=port)
