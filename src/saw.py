import pandas as pd

# 3 kriteria SAW (semua benefit)
KRITERIA = ["C1", "C2", "C3"]

NAMA_KRITERIA = {
    "C1": "Indeks beban penyakit",
    "C2": "Penduduk per tenaga kesehatan",
    "C3": "Penduduk per sarana kesehatan",
}


def roc(n: int) -> list[float]:
    """Bobot ROC untuk n elemen yang sudah diurutkan dari paling penting."""
    return [sum(1 / i for i in range(k, n + 1)) / n for k in range(1, n + 1)]


# --- Bobot antar kriteria: ROC (n = 3), urutan C1 > C2 > C3 ---
URUTAN_KRITERIA = ["C1", "C2", "C3"]
BOBOT_ROC = dict(zip(URUTAN_KRITERIA, roc(len(URUTAN_KRITERIA))))

# --- Bobot penyakit di dalam indeks beban penyakit: ROC (n = 4) ---
# Urutan: TB Paru > Diare > DBD > Pneumonia
PENYAKIT = ["TBC", "Diare", "DBD", "Pneumonia"]
NAMA_PENYAKIT = {
    "TBC": "TB Paru",
    "Diare": "Diare",
    "DBD": "DBD",
    "Pneumonia": "Pneumonia",
}
BOBOT_PENYAKIT = dict(zip(PENYAKIT, roc(len(PENYAKIT))))


def normalisasi(matriks: pd.DataFrame) -> pd.DataFrame:
    """Normalisasi min-max untuk kriteria benefit: r = (x - min) / (max - min)."""
    rentang = (matriks.max() - matriks.min()).replace(0, 1)
    return (matriks - matriks.min()) / rentang


def hitung_rasio_penyakit(df: pd.DataFrame) -> pd.DataFrame:
    """Kasus per 1.000 penduduk untuk tiap penyakit."""
    d = df.set_index("Kecamatan")
    return pd.DataFrame({p: d[p] / d["Penduduk"] * 1000 for p in PENYAKIT})


def hitung_indeks_penyakit(rasio: pd.DataFrame, bobot_penyakit: dict | None = None):
    """Rasio penyakit -> normalisasi min-max per penyakit -> jumlah berbobot.

    Mengembalikan (norm_penyakit, indeks).
    """
    bobot_penyakit = bobot_penyakit or BOBOT_PENYAKIT
    norm_penyakit = normalisasi(rasio)
    indeks = (norm_penyakit * pd.Series(bobot_penyakit)).sum(axis=1).rename("Indeks")
    return norm_penyakit, indeks


def hitung_matriks_keputusan(df: pd.DataFrame, bobot_penyakit: dict | None = None) -> pd.DataFrame:
    """Data mentah -> nilai kriteria C1..C3 per kecamatan."""
    d = df.set_index("Kecamatan")
    rasio = hitung_rasio_penyakit(df)
    _, indeks = hitung_indeks_penyakit(rasio, bobot_penyakit)
    m = pd.DataFrame(index=d.index)
    m["C1"] = indeks
    m["C2"] = d["Penduduk"] / d["Tenaga"]
    m["C3"] = d["Penduduk"] / d["Fasilitas"]
    return m


def hitung_terbobot(r: pd.DataFrame, bobot: dict) -> pd.DataFrame:
    """Kalikan tiap kolom ternormalisasi dengan bobotnya."""
    return r * pd.Series(bobot)


def hitung_ranking(terbobot: pd.DataFrame) -> pd.DataFrame:
    """Jumlahkan baris -> skor Vi, lalu urutkan dari terbesar."""
    hasil = terbobot.sum(axis=1).rename("Skor").to_frame()
    hasil = hasil.sort_values("Skor", ascending=False)
    hasil["Peringkat"] = range(1, len(hasil) + 1)
    return hasil


def jalankan_saw(
    df: pd.DataFrame,
    bobot: dict | None = None,
    bobot_penyakit: dict | None = None,
) -> dict:
    """Jalankan seluruh tahapan SAW, kembalikan tiap tahap."""
    bobot = bobot or BOBOT_ROC
    rasio = hitung_rasio_penyakit(df)
    norm_penyakit, indeks = hitung_indeks_penyakit(rasio, bobot_penyakit)
    matriks = hitung_matriks_keputusan(df, bobot_penyakit)
    r = normalisasi(matriks)
    terbobot = hitung_terbobot(r, bobot)
    ranking = hitung_ranking(terbobot)
    return {
        "rasio_penyakit": rasio,
        "norm_penyakit": norm_penyakit,
        "indeks_penyakit": indeks,
        "matriks": matriks,
        "normalisasi": r,
        "terbobot": terbobot,
        "ranking": ranking,
    }