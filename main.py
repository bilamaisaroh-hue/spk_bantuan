import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(
    page_title="SPK BANSOS - Metode SAW",
    page_icon="💗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------- TAMPILAN --------------------
st.markdown("""
<style>
    .stApp { background: #fff7fb; }
    [data-testid="stSidebar"] { background: #fce7f3; }
    h1, h2, h3 { color: #9d276b; }
    div[data-testid="stMetric"] {
        background: white; padding: 16px; border-radius: 14px;
        border: 1px solid #f3c6df;
    }
    .hero {
        background: linear-gradient(110deg, #f9a8d4, #fbcfe8);
        padding: 24px; border-radius: 18px; color: #70204d;
        margin-bottom: 18px;
    }
    .small-note { color: #7b4965; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>💗 Sistem Pendukung Keputusan Bantuan Sosial</h1>
  <p>Seleksi dan perangkingan calon penerima bantuan sosial menggunakan metode
  <b>Simple Additive Weighting (SAW)</b>.</p>
</div>
""", unsafe_allow_html=True)

# Semua kriteria diubah menjadi skor 1-5. Skor lebih tinggi berarti prioritas
# kerentanan lebih tinggi. Bobot contoh dapat disesuaikan dengan kebijakan resmi.
DEFAULT_WEIGHTS = {
    "Umur": 0.10,
    "Pekerjaan": 0.15,
    "Pendaftaran": 0.10,
    "Status perkawinan": 0.10,
    "Kondisi rumah": 0.15,
    "Pendidikan": 0.05,
    "Disabilitas": 0.15,
    "Aset": 0.10,
    "Jumlah tanggungan": 0.10,
}
CRITERIA = list(DEFAULT_WEIGHTS.keys())

if "calon" not in st.session_state:
    st.session_state.calon = []

def skor_umur(umur):
    if umur < 6:
        return 4
    if umur <= 17:
        return 3
    if umur <= 59:
        return 2
    return 5

def hitung_skor(data):
    return {
        "Umur": skor_umur(data["Umur"]),
        "Pekerjaan": {
            "Tidak bekerja": 5,
            "Pekerja informal": 4,
            "Buruh/harian lepas": 4,
            "Petani/nelayan kecil": 4,
            "Pensiunan": 3,
            "Karyawan tetap": 2,
            "Wiraswasta": 3,
        }[data["Pekerjaan"]],
        "Pendaftaran": {
            "Lengkap/terverifikasi": 5,
            "Dalam proses": 3,
            "Belum mendaftar": 1,
        }[data["Pendaftaran"]],
        "Status perkawinan": {
            "Janda/duda": 5,
            "Cerai hidup": 4,
            "Menikah": 3,
            "Belum menikah": 2,
        }[data["Status perkawinan"]],
        "Kondisi rumah": {
            "Tidak layak huni": 5,
            "Kurang layak": 4,
            "Sederhana/layak": 2,
            "Baik/permanen": 1,
        }[data["Kondisi rumah"]],
        "Pendidikan": {
            "Tidak/belum sekolah": 5,
            "SD/sederajat": 4,
            "SMP/sederajat": 3,
            "SMA/SMK": 2,
            "Perguruan tinggi": 1,
        }[data["Pendidikan"]],
        "Disabilitas": 5 if data["Disabilitas"] == "Ya" else 1,
        "Aset": {
            "Tidak memiliki aset produktif": 5,
            "Aset sangat terbatas": 4,
            "Aset sedang": 2,
            "Aset tinggi": 1,
        }[data["Aset"]],
        "Jumlah tanggungan": (
            1 if data["Jumlah tanggungan"] == 0 else
            2 if data["Jumlah tanggungan"] == 1 else
            3 if data["Jumlah tanggungan"] == 2 else
            4 if data["Jumlah tanggungan"] <= 4 else 5
        )
    }

def hitung_saw(daftar, bobot):
    if not daftar:
        return pd.DataFrame()
    matriks = [hitung_skor(item) for item in daftar]
    nilai_maks = {k: max(m[k] for m in matriks) for k in CRITERIA}
    hasil = []
    for item, skor in zip(daftar, matriks):
        # Semua kriteria sudah dikonversi menjadi benefit.
        # Normalisasi SAW: Rij = Xij / Max(Xj).
        nilai = sum((skor[k] / nilai_maks[k]) * bobot[k] for k in CRITERIA)
        baris = {
            "Nama": item["Nama"],
            "NIK": item["NIK"],
            "Nilai SAW": nilai,
            **{f"Skor {k}": skor[k] for k in CRITERIA}
        }
        hasil.append(baris)
    df = pd.DataFrame(hasil)
    df = df.sort_values("Nilai SAW", ascending=False).reset_index(drop=True)
    df.insert(0, "Peringkat", range(1, len(df) + 1))
    return df

# -------------------- SIDEBAR --------------------
st.sidebar.title("💗 Menu Aplikasi")
menu = st.sidebar.radio(
    "Pilih halaman",
    ["Dashboard", "Input Data Calon", "Data Calon", "Hasil Perangkingan", "Panduan SAW"]
)
st.sidebar.markdown("---")
st.sidebar.caption("SPK BANSOS • Metode SAW")
st.sidebar.caption("Bobot contoh untuk keperluan praktikum.")

# Bobot dapat diatur dari sidebar dan otomatis dinormalisasi.
st.sidebar.subheader("⚖️ Pengaturan Bobot")
st.sidebar.caption("Atur bobot tiap kriteria. Sistem menormalkan total bobot secara otomatis.")
weights_raw = {}
for k, v in DEFAULT_WEIGHTS.items():
    weights_raw[k] = st.sidebar.slider(k, 0.0, 1.0, float(v), 0.01, key=f"w_{k}")
total_bobot = sum(weights_raw.values())
if total_bobot == 0:
    bobot = DEFAULT_WEIGHTS.copy()
    st.sidebar.error("Total bobot tidak boleh 0. Bobot contoh digunakan.")
else:
    bobot = {k: v / total_bobot for k, v in weights_raw.items()}
st.sidebar.caption(f"Total bobot sebelum normalisasi: {total_bobot:.2f}")

# -------------------- DASHBOARD --------------------
if menu == "Dashboard":
    st.subheader("Dashboard")
    df_hasil = hitung_saw(st.session_state.calon, bobot)
    c1, c2, c3 = st.columns(3)
    c1.metric("Jumlah calon", len(st.session_state.calon))
    c2.metric("Jumlah kriteria", len(CRITERIA))
    c3.metric("Metode", "SAW")
    st.markdown("### Ringkasan aplikasi")
    st.write(
        "Aplikasi ini membantu mengolah data calon penerima bantuan sosial, "
        "menghitung nilai preferensi, dan menyusun urutan prioritas."
    )
    if not df_hasil.empty:
        st.markdown("### 5 calon dengan nilai tertinggi")
        tampil = df_hasil[["Peringkat", "Nama", "Nilai SAW"]].head(5).copy()
        tampil["Nilai SAW"] = tampil["Nilai SAW"].map(lambda x: f"{x:.4f}")
        st.dataframe(tampil, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada data calon. Buka menu **Input Data Calon** untuk menambahkan data.")

# -------------------- INPUT DATA --------------------
elif menu == "Input Data Calon":
    st.subheader("📝 Form Input Calon Penerima")
    with st.form("form_calon", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            nama = st.text_input("Nama lengkap *")
            nik = st.text_input("NIK / Nomor identitas *", max_chars=32)
            umur = st.number_input("Umur (tahun) *", min_value=0, max_value=120, value=30, step=1)
            pekerjaan = st.selectbox("Pekerjaan", [
                "Tidak bekerja", "Pekerja informal", "Buruh/harian lepas",
                "Petani/nelayan kecil", "Pensiunan", "Karyawan tetap", "Wiraswasta"
            ])
            pendaftaran = st.selectbox("Status pendaftaran", [
                "Lengkap/terverifikasi", "Dalam proses", "Belum mendaftar"
            ])
        with col2:
            status = st.selectbox("Status perkawinan", [
                "Menikah", "Belum menikah", "Janda/duda", "Cerai hidup"
            ])
            rumah = st.selectbox("Kondisi rumah", [
                "Tidak layak huni", "Kurang layak", "Sederhana/layak", "Baik/permanen"
            ])
            pendidikan = st.selectbox("Pendidikan terakhir", [
                "Tidak/belum sekolah", "SD/sederajat", "SMP/sederajat",
                "SMA/SMK", "Perguruan tinggi"
            ])
            disabilitas = st.selectbox("Memiliki anggota keluarga penyandang disabilitas?", ["Tidak", "Ya"])
            aset = st.selectbox("Kondisi aset", [
                "Tidak memiliki aset produktif", "Aset sangat terbatas", "Aset sedang", "Aset tinggi"
            ])
            tanggungan = st.number_input("Jumlah tanggungan keluarga", min_value=0, max_value=30, value=2, step=1)

        submitted = st.form_submit_button("💾 Simpan Data Calon", use_container_width=True)
        if submitted:
            if not nama.strip() or not nik.strip():
                st.error("Nama dan NIK/nomor identitas wajib diisi.")
            elif any(x["NIK"] == nik.strip() for x in st.session_state.calon):
                st.error("NIK/nomor identitas tersebut sudah terdaftar.")
            else:
                st.session_state.calon.append({
                    "Nama": nama.strip(), "NIK": nik.strip(), "Umur": int(umur),
                    "Pekerjaan": pekerjaan, "Pendaftaran": pendaftaran,
                    "Status perkawinan": status, "Kondisi rumah": rumah,
                    "Pendidikan": pendidikan, "Disabilitas": disabilitas,
                    "Aset": aset, "Jumlah tanggungan": int(tanggungan)
                })
                st.success(f"Data {nama.strip()} berhasil disimpan.")

# -------------------- DATA CALON --------------------
elif menu == "Data Calon":
    st.subheader("📋 Data Calon Penerima")
    if st.session_state.calon:
        df = pd.DataFrame(st.session_state.calon)
        st.dataframe(df, use_container_width=True, hide_index=True)
        pilihan = st.selectbox("Pilih NIK untuk menghapus data", ["-- pilih --"] + [x["NIK"] for x in st.session_state.calon])
        if st.button("🗑️ Hapus data terpilih", disabled=(pilihan == "-- pilih --")):
            st.session_state.calon = [x for x in st.session_state.calon if x["NIK"] != pilihan]
            st.success("Data berhasil dihapus.")
            st.rerun()
        csv_data = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("⬇️ Unduh data calon (CSV)", csv_data, "data_calon_bansos.csv", "text/csv")
    else:
        st.info("Belum ada data calon yang tersimpan.")

# -------------------- HASIL SAW --------------------
elif menu == "Hasil Perangkingan":
    st.subheader("🏆 Hasil Perangkingan Metode SAW")
    if st.session_state.calon:
        df = hitung_saw(st.session_state.calon, bobot)
        st.write("Nilai preferensi berada pada rentang 0 sampai 1. Nilai lebih tinggi menunjukkan prioritas lebih tinggi berdasarkan bobot dan aturan skor yang digunakan.")
        view = df.copy()
        view["Nilai SAW"] = view["Nilai SAW"].map(lambda x: round(x, 4))
        st.dataframe(view, use_container_width=True, hide_index=True)
        pemenang = df.iloc[0]
        st.success(f"Prioritas tertinggi saat ini: {pemenang['Nama']} (nilai {pemenang['Nilai SAW']:.4f}).")
        st.caption("Hasil ini adalah rekomendasi pemeringkatan, bukan keputusan otomatis untuk menerima atau menolak bantuan.")
        csv_hasil = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("⬇️ Unduh hasil perangkingan (CSV)", csv_hasil, "hasil_perangkingan_saw.csv", "text/csv")
    else:
        st.warning("Masukkan data calon terlebih dahulu.")

# -------------------- PANDUAN --------------------
elif menu == "Panduan SAW":
    st.subheader("📘 Panduan Perhitungan Metode SAW")
    st.markdown("""
**1. Menentukan kriteria dan bobot**

Setiap kriteria memiliki bobot kepentingan. Bobot awal contoh berjumlah 1 atau 100%.
Bobot pada sidebar dapat diubah; aplikasi menormalkan bobot agar totalnya menjadi 1.

**2. Memberikan rating**

Setiap calon memperoleh skor 1–5 pada setiap kriteria. Skor lebih tinggi berarti
tingkat kerentanan/prioritas lebih tinggi sesuai aturan contoh di aplikasi.

**3. Normalisasi**

Karena seluruh kriteria telah dikonversi menjadi skor manfaat (benefit), normalisasi:

`Rij = Xij / Max(Xj)`

**4. Menghitung nilai preferensi**

`Vi = Σ (Wj × Rij)`

Calon diurutkan dari nilai Vi terbesar ke terkecil.
""")
    st.markdown("### Aturan skor contoh")
    aturan = {
        "Umur": "0–5 tahun = 4; 6–17 = 3; 18–59 = 2; ≥60 = 5",
        "Pekerjaan": "Tidak bekerja = 5; informal/buruh/petani kecil = 4; pensiunan/wiraswasta = 3; karyawan tetap = 2",
        "Pendaftaran": "Lengkap/terverifikasi = 5; dalam proses = 3; belum mendaftar = 1",
        "Status perkawinan": "Janda/duda = 5; cerai hidup = 4; menikah = 3; belum menikah = 2",
        "Kondisi rumah": "Tidak layak = 5; kurang layak = 4; sederhana = 2; baik = 1",
        "Pendidikan": "Tidak/belum sekolah = 5; SD = 4; SMP = 3; SMA/SMK = 2; perguruan tinggi = 1",
        "Disabilitas": "Ya = 5; tidak = 1 (indikator kerentanan, bukan penalti)",
        "Aset": "Tidak ada aset produktif = 5; sangat terbatas = 4; sedang = 2; tinggi = 1",
        "Tanggungan": "0 = 1; 1 = 2; 2 = 3; 3–4 = 4; >4 = 5"
    }
    for k, v in aturan.items():
        st.markdown(f"- **{k}:** {v}")
    st.warning(
        "Penting: aturan skor dan bobot di atas hanya contoh akademik. "
        "Untuk penggunaan nyata, sesuaikan dengan regulasi program bantuan, "
        "verifikasi lapangan, perlindungan data pribadi, dan peninjauan petugas. "
        "Jangan menggunakan hasil SAW sebagai satu-satunya dasar untuk menolak bantuan."
    )

st.markdown("---")
st.markdown('<p class="small-note">Aplikasi Praktikum SPK • Python + Streamlit • Metode SAW</p>', unsafe_allow_html=True)
