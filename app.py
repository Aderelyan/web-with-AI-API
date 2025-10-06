import os
import json
from dotenv import load_dotenv
import google.generativeai as genai
from flask import Flask, request, jsonify, render_template

load_dotenv()
# --- SETUP & KONFIGURASI ---
app = Flask(__name__)
api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)

# --- (BARU) Fungsi Pembantu untuk Mengurai Nilai ---
def _hitung_poin_kualitas_awal(detail_nilai_text):
    """
    Fungsi ini menggunakan Gemini untuk membaca teks detail nilai
    dan mengekstrak total SKS serta total poin kualitas.
    """
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    Analisis teks berikut yang berisi detail nilai kuliah. Hitung total SKS dan total poin kualitas.
    Gunakan bobot nilai WAJIB berikut: A=4, AB=3.5, B=3, BC=2.5, C=2, D=1, E=0. tidak ada rentang nilai selain yang telah di sebutkan disini
    Teks: "{detail_nilai_text}"

    Jawab HANYA dalam format JSON yang valid dengan kunci "total_sks_terhitung" dan "total_poin_kualitas".
    Contoh Teks: "kalkulus 4sks=A, fisika 3sks=AB"
    Contoh Jawaban: {{"total_sks_terhitung": 7, "total_poin_kualitas": 26.5}}
    """
    
    response = model.generate_content(prompt)
    
    # Parsing jawaban JSON dari Gemini
    try:
        # Menghapus markdown jika ada
        cleaned_response = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(cleaned_response)
        return data["total_sks_terhitung"], data["total_poin_kualitas"]
    except (json.JSONDecodeError, KeyError):
        # Jika Gemini tidak memberikan format yang benar, kembalikan nilai default
        return 0, 0

# --- Route untuk Halaman Utama ---
@app.route("/")
def home():
    return render_template("index.html")

# --- Route untuk Prediksi ---
@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json()
    sks_maksimal = data.get("sks_maksimal")
    jurusan = data.get("jurusan")
    detail_nilai = data.get("detail_nilai")
    ipk_diinginkan = data.get("ipk_diinginkan")

    # 1. Gunakan Gemini untuk mengurai input nilai
    sks_ditempuh, poin_kualitas_ditempuh = _hitung_poin_kualitas_awal(detail_nilai)

    # Jika parsing gagal, kirim pesan error
    if sks_ditempuh == 0:
        return jsonify({"error": "Gagal memahami detail nilai yang Anda masukkan. Coba format yang lebih jelas."}), 400

    # 2. Lakukan perhitungan matematis
    ipk_sekarang = poin_kualitas_ditempuh / sks_ditempuh
    sisa_sks = sks_maksimal - sks_ditempuh
    
    if sisa_sks <= 0:
         return jsonify({"prediction_text": "Anda sudah menempuh semua SKS yang dibutuhkan."})

    poin_kualitas_total_target = ipk_diinginkan * sks_maksimal
    poin_kualitas_sisa_dibutuhkan = poin_kualitas_total_target - poin_kualitas_ditempuh
    ipk_wajib_sisa_sks = poin_kualitas_sisa_dibutuhkan / sisa_sks

    # 3. Buat prompt utama untuk Gemini
    prompt_utama = f"""
    Anda adalah seorang penasihat akademik yang bijak dan suportif. Seorang mahasiswa dari jurusan {jurusan} memberikan data berikut:
    - IPK saat ini: {ipk_sekarang:.2f}
    - Sisa SKS hingga lulus: {sisa_sks}
    - Target IPK akhir: {ipk_diinginkan}
    - IPK rata-rata yang wajib diraih di sisa SKS: {ipk_wajib_sisa_sks:.2f}

    Tugas Anda adalah memberikan jawaban dalam format naratif yang berisi:
    1. Analisis singkat tentang seberapa realistis target tersebut (apakah IPK wajib di atas 4.0 atau di bawah 1.0).
    2. Beberapa kemungkinan skenario atau strategi.
    3. Berikan tips atau saran konkret yang relevan dengan jurusannya.
    4. Tutup dengan kalimat yang memotivasi.
    """
    
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt_utama)
        return jsonify({"prediction_text": response.text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)