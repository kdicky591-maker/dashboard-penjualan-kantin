import streamlit as st
import pandas as pd

# Konfigurasi halaman utama
st.set_page_config(page_title="Dashboard Penjualan Kantin", layout="wide")


# Bersihkan kolom angka agar aman walau ada teks/simbol
def bersihkan_angka(series: pd.Series) -> pd.Series:
    return pd.to_numeric(
        series.astype(str).str.replace(r"[^\d.-]", "", regex=True),
        errors="coerce",
    ).fillna(0)


# 1. Fungsi memuat dan mengolah data CSV (dengan cache agar cepat saat rerun)
@st.cache_data
def muat_data(path_file: str) -> pd.DataFrame:
    df = pd.read_csv(path_file)
    df["terjual"] = bersihkan_angka(df["terjual"])
    df["harga_satuan"] = bersihkan_angka(df["harga_satuan"])
    df["total_pendapatan"] = df["terjual"] * df["harga_satuan"]
    return df


# 2. Fungsi untuk memfilter data berdasarkan pilihan sidebar
def filter_data(df: pd.DataFrame, kategori_pilih: list, hari_pilih: str) -> pd.DataFrame:
    hasil = df[df["kategori"].isin(kategori_pilih)]
    if hari_pilih != "Semua Hari":
        hasil = hasil[hasil["hari"] == hari_pilih]
    return hasil


# --- JUDUL UTAMA ---
st.title("📊 Dashboard Penjualan Kantin Kampus")
st.write("Pantau performa penjualan menu makanan, minuman, dan camilan harian.")

# Memuat dataset utama
data_awal = muat_data("penjualan_kantin.csv")

# --- SIDEBAR (FILTER & UNGGAH CSV OPSIONAL) ---
st.sidebar.header("Filter Data")

file_unggah = st.sidebar.file_uploader("Unggah CSV lain (opsional)", type="csv")
if file_unggah is not None:
    df_unggah = pd.read_csv(file_unggah)
    df_unggah["terjual"] = bersihkan_angka(df_unggah["terjual"])
    df_unggah["harga_satuan"] = bersihkan_angka(df_unggah["harga_satuan"])
    df_unggah["total_pendapatan"] = df_unggah["terjual"] * df_unggah["harga_satuan"]
    data_awal = df_unggah

# Filter 1: Multiselect Kategori
daftar_kategori = data_awal["kategori"].unique().tolist()
kategori_terpilih = st.sidebar.multiselect(
    "Pilih Kategori Menu:",
    options=daftar_kategori,
    default=daftar_kategori
)

# Filter 2: Selectbox Hari
daftar_hari = ["Semua Hari"] + data_awal["hari"].unique().tolist()
hari_terpilih = st.sidebar.selectbox("Pilih Hari:", options=daftar_hari)

# Terapkan filter
data_tampil = filter_data(data_awal, kategori_terpilih, hari_terpilih)

# --- KONTEN UTAMA ---
if len(data_tampil) == 0:
    st.warning("Data tidak ditemukan. Silakan pilih minimal satu kategori di sidebar.")
else:
    kol1, kol2, kol3 = st.columns(3)

    total_porsi = int(data_tampil["terjual"].sum())
    total_omzet = int(data_tampil["total_pendapatan"].sum())
    rata_omzet = round(data_tampil["total_pendapatan"].mean(), 0)

    kol1.metric("Total Porsi Terjual", f"{total_porsi} porsi")
    kol2.metric("Total Pendapatan", f"Rp {total_omzet:,}".replace(",", "."))
    kol3.metric("Rata-rata / Transaksi", f"Rp {int(rata_omzet):,}".replace(",", "."))

    st.divider()

    tab_grafik, tab_tabel = st.tabs(["📈 Grafik Penjualan", "📋 Data Lengkap"])

    with tab_grafik:
        st.subheader("Total Porsi Terjual per Menu")
        grafik_menu = (
            data_tampil.groupby("menu", as_index=False)["terjual"]
            .sum()
            .sort_values(by="terjual", ascending=False)
        )
        st.bar_chart(grafik_menu, x="menu", y="terjual")

    with tab_tabel:
        st.subheader("Rincian Data Penjualan")
        st.dataframe(data_tampil, use_container_width=True)

# --- FITUR TAMBAHAN: SESSION STATE & EXPANDER ---
with st.expander("📝 Catatan Evaluasi Pengelola Kantin"):
    if "catatan_kantin" not in st.session_state:
        st.session_state["catatan_kantin"] = []

    with st.form("form_catatan", clear_on_submit=True):
        input_catatan = st.text_input("Tulis catatan evaluasi (misal: Stok Es Teh perlu ditambah hari Jumat):")
        simpan = st.form_submit_button("Simpan Catatan")

        if simpan and input_catatan.strip() != "":
            st.session_state["catatan_kantin"].append(input_catatan)

    if len(st.session_state["catatan_kantin"]) > 0:
        for idx, teks in enumerate(st.session_state["catatan_kantin"], start=1):
            st.write(f"{idx}. {teks}")
        if st.button("Hapus Semua Catatan"):
            st.session_state["catatan_kantin"] = []
            st.rerun()
    else:
        st.caption("Belum ada catatan tersimpan pada sesi ini.")