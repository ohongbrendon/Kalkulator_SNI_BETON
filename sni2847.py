"""Tulangan minimum & maksimum balok, kolom, dan pelat - SNI 2847:2019.

Modul ini hanya berisi hitungan (tanpa tampilan), sehingga bisa diimpor:

    from sni2847 import hitung_balok
    hasil = hitung_balok(b=300, h=500, fc=30, fy=420)
    print(hasil.as_min, hasil.as_max)

Satuan: mm, mm2, MPa. Pu dalam kN.
Halaman yang disebut adalah nomor halaman tercetak ("... dari 695").
Berlaku untuk beton nonprategang, berat normal.
"""
from dataclasses import dataclass, field
from math import ceil, floor, pi, sqrt

ES = 200_000.0      # MPa, 20.2.2.2
ECU = 0.003         # 22.2.2.1
DAERAH = ("Lapangan", "Tumpuan menerus", "Tumpuan tepi monolit", "Sudut luar", "Kantilever")
SISTEM = ("Biasa (SRPMB)", "Menengah (SRPMM)", "Khusus (SRPMK)")

# Pasal acuan -> (halaman tercetak, isi ringkas)
PASAL = {
    "7.3.3.1": (121, "Pelat satu arah nonprategang: εt sekurang-kurangnya 0,004."),
    "7.6.1.1": (123, "As,min pelat satu arah. fy < 420: 0,0020Ag. "
                     "fy ≥ 420: terbesar dari 0,0018·420/fy·Ag dan 0,0014Ag."),
    "7.7.2.3": (126, "Pelat satu arah: spasi maksimum tulangan ulir 3h dan 450 mm."),
    "7.7.3.1": (127, "Gaya tarik atau tekan pada tulangan di setiap penampang pelat harus disediakan pada "
                     "tiap sisi penampang."),
    "7.7.3.8.2": (128, "Pelat satu arah: sedikitnya ¼ tulangan momen positif maksimum diteruskan sepanjang "
                       "bawah pelat ke tumpuan, minimal 150 mm (selain tumpuan sederhana)."),
    "8.3.3.1": (136, "Pelat dua arah nonprategang: εt sekurang-kurangnya 0,004."),
    "8.6.1.1": (145, "As,min pelat dua arah, dekat muka tarik pada arah yang ditinjau. "
                     "fy < 420: 0,0020Ag. fy ≥ 420: terbesar dari 0,0018·420/fy·Ag dan 0,0014Ag."),
    "8.7.2.2": (149, "Pelat dua arah solid: spasi maksimum 2h dan 450 mm pada penampang kritis; "
                     "3h dan 450 mm pada penampang lainnya."),
    "8.7.3.1": (150, "Sudut luar pelat dua arah yang ditumpu dinding tepi atau balok tepi dengan αf > 1,0: "
                     "tulangan atas DAN bawah harus didesain untuk Mu sebesar momen positif maksimum panel."),
    "8.7.3.1.2": (150, "Tulangan sudut dipasang sejauh 1/5 bentang terpanjang dari sudut, pada tiap arah."),
    "8.7.4.1.1": (151, "Tepi diskontinu pelat dua arah: tulangan momen positif diteruskan ke tepi dan tertanam "
                       "minimal 150 mm; tulangan momen negatif diangkur ke balok tepi, kolom, atau dinding."),
    "8.7.4.1.3": (151, "Pelat dua arah tanpa balok: panjang tulangan atas dan bawah minimal sesuai Gambar "
                       "8.7.4.1.3a (hlm. 152). Penjelasan: bila ℓn/h < 15, pertimbangkan tulangan atas menerus."),
    "8.7.4.2.1": (153, "Pelat tanpa balok: semua tulangan bawah lajur kolom harus menerus atau disambung penuh."),
    "9.3.3.1": (181, "Balok nonprategang dengan Pu < 0,10f'c·Ag: εt sekurang-kurangnya 0,004."),
    "9.6.1.2": (189, "As,min balok: terbesar dari 0,25√f'c/fy·bw·d dan 1,4/fy·bw·d. Balok statis "
                     "tertentu dengan sayap tertarik: bw diganti nilai terkecil dari bf dan 2bw."),
    "9.6.3.3": (192, "Av,min/s balok: terbesar dari 0,062√f'c·bw/fyt dan 0,35bw/fyt."),
    "9.7.6.2.2": (202, "Spasi maksimum tulangan geser balok. Vs ≤ 0,33√f'c·bw·d: d/2 dan 600 mm. "
                       "Vs lebih besar: d/4 dan 300 mm."),
    "10.6.1.1": (214, "Tulangan longitudinal kolom sekurang-kurangnya 0,01Ag dan tidak melebihi 0,08Ag."),
    "R10.6.1.1": (215, "Penjelasan: sebaiknya tidak lebih dari 4% bila tulangan disambung lewatan, "
                       "karena jumlah tulangan menjadi dua kali lipat di daerah sambungan."),
    "10.6.2.2": (216, "Av,min kolom: terbesar dari 0,062√f'c·bw·s/fyt dan 0,35bw·s/fyt."),
    "10.7.3.1": (216, "Jumlah minimum batang: 4 dalam sengkang ikat segi empat atau lingkaran."),
    "10.7.6.2": (221, "Kolom: sengkang paling bawah dan paling atas dipasang tidak lebih dari setengah spasi sengkang "
                      "dari muka pondasi, pelat, atau tulangan horizontal terbawah komponen di atasnya."),
    "10.7.6.5.2": (223, "Spasi maksimum tulangan geser kolom. Vs ≤ 0,33√f'c·bw·d: d/2 dan 600 mm. "
                        "Vs lebih besar: d/4 dan 300 mm."),
    "18.4.2.1": (369, "Balok SRPMM: paling sedikit dua batang menerus di sisi atas dan bawah."),
    "18.4.2.4": (370, "Sengkang ujung balok SRPMM sepanjang 2h dari muka tumpuan: terkecil dari d/4, 8db, 24ds, "
                      "300 mm. Sengkang pertama tidak lebih dari 50 mm dari muka tumpuan."),
    "18.4.2.5": (370, "Balok SRPMM: spasi sengkang tidak lebih dari d/2 sepanjang bentang."),
    "18.4.3.3": (372, "Sengkang ujung kolom SRPMM sepanjang ℓo: terkecil dari 8db, 24ds, "
                      "setengah dimensi terkecil kolom, 300 mm. ℓo: terbesar dari ℓu/6, dimensi terbesar "
                      "penampang, dan 450 mm."),
    "18.4.3.4": (372, "Kolom SRPMM: sengkang pertama tidak lebih dari so/2 dari muka joint."),
    "18.6.2.1": (377, "Balok SRPMK: bentang bersih ℓn minimal 4d; bw sekurangnya nilai terkecil dari 0,3h dan 250 mm."),
    "18.6.3.1": (378, "Balok SRPMK: minimal dua batang menerus atas dan bawah; As tidak kurang dari "
                      "9.6.1.2; rasio tulangan tidak melebihi 0,025, baik atas maupun bawah."),
    "18.6.3.2": (379, "Balok SRPMK: di muka joint Mn positif ≥ ½ Mn negatif; di setiap penampang Mn positif dan "
                      "negatif ≥ ¼ Mn maksimum di muka kedua joint."),
    "18.6.3.3": (379, "Sambungan lewatan balok SRPMK: tidak boleh di dalam joint, dalam jarak 2h dari muka joint, atau "
                      "2h dari penampang leleh. Sengkang sepanjang sambungan: spasi terkecil dari d/4 dan 100 mm."),
    "18.6.4.1": (380, "Balok SRPMK: sengkang pengekang sepanjang 2h dari muka kolom di kedua ujung, dan 2h di kedua "
                      "sisi penampang yang mungkin leleh."),
    "18.6.4.4": (381, "Sengkang pengekang balok SRPMK: terkecil dari d/4, 6db, 150 mm. Sengkang pertama tidak lebih "
                      "dari 50 mm dari muka kolom."),
    "18.6.4.6": (381, "Balok SRPMK di luar daerah pengekangan: spasi tidak lebih dari d/2."),
    "18.7.2.1": (385, "Kolom SRPMK: dimensi terkecil tidak kurang dari 300 mm; rasio sisi tidak kurang dari 0,4."),
    "18.7.4.1": (386, "Kolom SRPMK: Ast tidak kurang dari 0,01Ag dan tidak lebih dari 0,06Ag."),
    "18.7.4.2": (386, "Kolom SRPMK dengan sengkang bundar: minimal 6 batang longitudinal."),
    "18.7.4.3": (386, "Kolom SRPMK: sambungan lewatan hanya di daerah tengah tinggi kolom, sebagai sambungan tarik, "
                      "dan dilingkupi sengkang sesuai 18.7.5.2 dan 18.7.5.3."),
    "18.7.5.1": (386, "Pengekang kolom SRPMK sepanjang ℓo dari tiap muka joint: terbesar dari tinggi penampang kolom, "
                      "ℓu/6, dan 450 mm (386-387)."),
    "18.7.5.2": (387, "Kolom SRPMK: hx tidak melebihi 350 mm. Bila Pu > 0,3Ag·f'c atau f'c > 70 MPa, "
                      "setiap batang harus ditumpu lateral dan hx tidak melebihi 200 mm (hlm. 387-388)."),
    "18.7.5.3": (389, "Spasi pengekang kolom SRPMK: terkecil dari ¼ dimensi terkecil, 6db, dan "
                      "so = 100 + (350 − hx)/3, dengan 100 ≤ so ≤ 150 mm."),
    "18.7.5.4": (390, "Pengekang kolom SRPMK. Persegi, Ash/(s·bc): terbesar dari (a) 0,3(Ag/Ach−1)f'c/fyt, "
                      "(b) 0,09f'c/fyt, dan (c) 0,2kf·kn·Pu/(fyt·Ach). Bundar, ρs: terbesar dari "
                      "(d) 0,45(Ag/Ach−1)f'c/fyt, (e) 0,12f'c/fyt, dan (f) 0,35kf·Pu/(fyt·Ach). "
                      "(c) dan (f) berlaku bila Pu > 0,3Ag·f'c atau f'c > 70 MPa."),
    "18.7.5.5": (390, "Kolom SRPMK di luar ℓo: spasi tidak melebihi 6db dan 150 mm."),
    "19.2.1.1": (433, "f'c minimum 17 MPa (umum) dan 21 MPa (rangka momen khusus)."),
    "20.2.2.4": (447, "Batas fy dan fyt untuk hitungan, Tabel 20.2.2.4a (halaman 447-449)."),
    "21.2.2": (471, "Penampang terkontrol tarik bila εt ≥ 0,005, sehingga ϕ = 0,90."),
    "22.2.2.4.3": (478, "β1 = 0,85 untuk 17 ≤ f'c ≤ 28; 0,85 − 0,05(f'c − 28)/7 untuk 28 < f'c < 55; "
                        "0,65 untuk f'c ≥ 55."),
    "22.5.1.2": (483, "Vu ≤ ϕ(Vc + 0,66√f'c·bw·d), sehingga Vs maksimum = 0,66√f'c·bw·d. "
                      "CATATAN: PDF SNI mencetak 0,066. Program memakai 0,66 sesuai ACI 318M-14 "
                      "yang diacu, karena 0,066 bertentangan dengan batas 0,33√f'c di Tabel 9.7.6.2.2."),
    "22.5.2.2": (483, "Penampang lingkaran: d = 0,8 diameter dan bw = diameter."),
    "24.3.2": (550, "Spasi maksimum untuk kontrol retak: terkecil dari 380(280/fs) − 2,5cc dan "
                    "300(280/fs). fs boleh diambil 2/3 fy (24.3.2.1)."),
    "24.4.3.2": (553, "Tulangan susut dan suhu. fy < 420: 0,0020Ag. fy ≥ 420: terbesar dari "
                      "0,0018·420/fy·Ag dan 0,0014Ag."),
    "24.4.3.3": (553, "Spasi tulangan susut dan suhu: tidak melebihi 5h dan 450 mm."),
    "25.2.1": (559, "Spasi bersih tulangan sejajar: terbesar dari 25 mm, db, dan (4/3)dagg."),
    "25.2.2": (559, "Tulangan sejajar dalam dua lapisan horizontal atau lebih: spasi bersih antar lapisan "
                    "paling sedikit 25 mm."),
    "25.2.3": (560, "Spasi bersih tulangan longitudinal kolom: terbesar dari 40 mm, 1,5db, dan (4/3)dagg."),
    "25.7.2.1": (599, "Sengkang ikat: spasi terkecil dari 16db, 48ds, dan dimensi terkecil komponen."),
}


@dataclass
class Baris:
    uraian: str
    nilai: str
    rumus: str
    pasal: str = ""


@dataclass
class Hasil:
    judul: str
    as_min: float
    as_max: float
    satuan: str = "mm²"
    baris: list = field(default_factory=list)
    catatan: list = field(default_factory=list)
    ringkas_min: str = ""
    ringkas_max: str = ""
    sengkang: str = "-"
    lapis: str = ""        # pelat: kesimpulan 1 atau 2 lapis
    panduan: str = ""
    gambar: dict = field(default_factory=dict)   # data untuk gambar.py

    def tambah(self, uraian, nilai, rumus="", pasal=""):
        self.baris.append(Baris(uraian, nilai, rumus, pasal))

    def pasal_dipakai(self):
        """Kunci PASAL yang dirujuk, urut kemunculan."""
        urut = []
        for b in self.baris:
            for p in b.pasal.split("; "):
                if p and p not in urut:
                    urut.append(p)
        return urut


def f(x, n=0):
    """Format angka gaya Indonesia: 1.234,5"""
    return f"{x:,.{n}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def luas(d):
    return pi * d * d / 4


def beta1(fc):
    if fc <= 28:
        return 0.85
    if fc >= 55:
        return 0.65
    return 0.85 - 0.05 * (fc - 28) / 7


def as_dari_regangan(b, dt, fc, fy, et):
    """As tulangan tunggal persegi saat regangan tarik terluar = et."""
    c = ECU / (ECU + et) * dt
    fs = min(fy, ES * et)
    return 0.85 * fc * beta1(fc) * c * b / fs


def rasio_susut(fy):
    """Tabel 7.6.1.1, 8.6.1.1, 24.4.3.2."""
    return 0.0020 if fy < 420 else max(0.0018 * 420 / fy, 0.0014)


def _positif(**nilai):
    for nama, v in nilai.items():
        if not v > 0:
            raise ValueError(f"{nama} harus lebih besar dari 0.")


def _cek_bahan(r, fc, fy, sistem, fyt=None):
    batas = 21 if sistem == 2 else 17
    if fc < batas:
        r.catatan.append(f"f'c = {f(fc, 1)} MPa di bawah minimum {batas} MPa (19.2.1.1).")
    if sistem == 2 and fy > 420:
        r.catatan.append("fy > 420 MPa tidak diizinkan untuk tulangan longitudinal SRPMK (20.2.2.4).")
    elif fy > 550:
        r.catatan.append("fy > 550 MPa melampaui batas tulangan lentur/aksial (20.2.2.4).")
    if fyt and fyt > 420:
        r.catatan.append("fyt > 420 MPa: hitungan geser memakai 420 MPa (20.2.2.4).")


def _av_min(b, fc, fyt):
    return max(0.062 * sqrt(fc) * b / fyt, 0.35 * b / fyt)


def _baris_geser(r, label, bw, fc, fyt, kaki, ds, s_pakai, pasal_min):
    """Av/s min dan max. Mengembalikan spasi terbesar yang memenuhi Av,min."""
    fyv = min(fyt, 420)
    mn, mx = _av_min(bw, fc, fyv), 0.66 * sqrt(fc) * bw / fyv
    av = kaki * luas(ds)
    r.tambah(f"Av/s minimum{label}", f"{f(mn, 3)} mm²/mm",
             f"maks(0,062√{f(fc, 1)}; 0,35) × {f(bw)}/{f(fyv)}", pasal_min)
    r.tambah(f"Av/s maksimum{label}", f"{f(mx, 3)} mm²/mm",
             f"0,66√{f(fc, 1)} × {f(bw)}/{f(fyv)}", "22.5.1.2")
    if av / s_pakai > mx:
        r.catatan.append(f"Sengkang {kaki}D{f(ds)}-{f(s_pakai)}{label} melampaui Av/s maksimum.")
    return av / mn


def _bulat_spasi(s):
    """Bulatkan ke bawah kelipatan 5 mm."""
    return max(5, floor(s / 5 + 1e-9) * 5)


def letak_sengkang(panjang, zona, s1, s2, awal):
    """Letak sengkang diukur dari muka tumpuan: spasi s1 sepanjang zona di kedua ujung, sisanya ≤ s2."""
    n1 = max(0, ceil((zona - awal) / s1 - 1e-9))
    tepi = awal + n1 * s1                       # sengkang rapat terakhir, tidak kurang dari zona
    sisa = panjang - 2 * tepi
    if sisa <= 0:                               # kedua zona bertemu: rapat sepanjang bentang
        n = max(1, ceil((panjang - 2 * awal) / s1 - 1e-9))
        x = [awal + (panjang - 2 * awal) * i / n for i in range(n + 1)]
        return dict(panjang=panjang, zona=zona, penuh=True, ujung=n + 1, tengah=0,
                    s_tengah=(panjang - 2 * awal) / n, x=x)
    n2 = ceil(sisa / s2 - 1e-9)
    kiri = [awal + i * s1 for i in range(n1 + 1)]
    x = kiri + [tepi + sisa * i / n2 for i in range(1, n2)] + [panjang - v for v in reversed(kiri)]
    return dict(panjang=panjang, zona=zona, penuh=False, ujung=n1 + 1, tengah=n2 - 1, s_tengah=sisa / n2, x=x)


def _cek_panjang(v, nama):
    if v and not 500 <= v <= 50_000:
        raise ValueError(f"{nama} harus antara 500 dan 50.000 mm, atau 0 bila tanpa potongan memanjang.")


def _baris_letak(r, p, s1):
    if p["penuh"]:
        ket = f"{p['ujung']} @{f(p['s_tengah'])} sepanjang bentang"
        r.catatan.append(f"Daerah rapat dari kedua ujung bertemu: pasang s ≤ {s1} mm sepanjang bentang.")
    elif p["zona"]:
        ket = f"ujung 2 × {p['ujung']} @{s1}; tengah {p['tengah']} @{f(p['s_tengah'])}"
    else:
        ket = f"merata @{f(p['s_tengah'])}"
    r.tambah("► Jumlah sengkang", f"{len(p['x'])} buah", ket)


# ------------------------------------------------------------------ BALOK
def hitung_balok(b, h, fc, fy, fyt=420, selimut=40, db=19, ds=10, kaki=2,
                 lapis=1, dagg=20, bf=0, sistem=2, nama="Balok", ln=0):
    """bf diisi hanya untuk balok statis tertentu dengan sayap tertarik.
    ln = bentang bersih untuk potongan memanjang; 0 = tidak dihitung."""
    _cek_panjang(ln, "ln")
    _positif(b=b, h=h, fc=fc, fy=fy, fyt=fyt, selimut=selimut, db=db, ds=ds, kaki=kaki, dagg=dagg)
    if lapis not in (1, 2):
        raise ValueError("Jumlah lapis tulangan harus 1 atau 2.")
    if bf and bf < b:
        raise ValueError("bf tidak boleh lebih kecil dari b.")
    dt = h - selimut - ds - db / 2
    d = dt if lapis == 1 else dt - (25 + db) / 2
    if d <= 0:
        raise ValueError("Tinggi efektif d ≤ 0. Periksa h, selimut, dan diameter.")

    r = Hasil(f"{nama} {f(b)}×{f(h)}", 0, 0)
    ab = luas(db)
    r.tambah("Tinggi efektif d", f"{f(d, 1)} mm",
             f"{f(h)} − {f(selimut)} − {f(ds)} − {f(db)}/2"
             + ("" if lapis == 1 else f" − (25 + {f(db)})/2"))

    bmin = min(bf, 2 * b) if bf else b
    a1, a2 = 0.25 * sqrt(fc) / fy * bmin * d, 1.4 / fy * bmin * d
    r.as_min = max(a1, a2)
    r.tambah("As,min (a)", f"{f(a1)} mm²", f"0,25√{f(fc, 1)}/{f(fy)} × {f(bmin)} × {f(d, 1)}", "9.6.1.2")
    r.tambah("As,min (b)", f"{f(a2)} mm²", f"1,4/{f(fy)} × {f(bmin)} × {f(d, 1)}", "9.6.1.2")

    b1 = beta1(fc)
    r.tambah("β1", f(b1, 3), f"f'c = {f(fc, 1)} MPa", "22.2.2.4.3")
    a004 = as_dari_regangan(b, dt, fc, fy, 0.004)
    a005 = as_dari_regangan(b, dt, fc, fy, 0.005)
    r.tambah("As pada εt = 0,004", f"{f(a004)} mm²",
             f"0,85 × {f(fc, 1)} × {f(b1, 3)} × (3/7 × {f(dt, 1)}) × {f(b)}/{f(fy)}", "9.3.3.1")
    r.as_max = a004
    pasal_min, pasal_max = "9.6.1.2", "9.3.3.1"
    if sistem == 2:
        a025 = 0.025 * b * d
        r.tambah("As pada ρ = 0,025", f"{f(a025)} mm²", f"0,025 × {f(b)} × {f(d, 1)}", "18.6.3.1")
        r.as_max = min(a004, a025)
        pasal_min = "9.6.1.2; 18.6.3.1"
        pasal_max = "18.6.3.1" if a025 < a004 else "9.3.3.1"

    nmin = max(2, ceil(r.as_min / ab - 1e-9))
    nmax = floor(r.as_max / ab + 1e-9)
    r.tambah("► As MINIMUM", f"{f(r.as_min)} mm²",
             f"ρ = {f(r.as_min / (b * d) * 100, 2)}% → minimal {nmin}D{f(db)}", pasal_min)
    r.tambah("► As MAKSIMUM", f"{f(r.as_max)} mm²",
             f"ρ = {f(r.as_max / (b * d) * 100, 2)}% → maksimal {nmax}D{f(db)}", pasal_max)
    r.tambah("As agar ϕ = 0,90 (saran)", f"{f(min(a005, r.as_max))} mm²",
             "As pada εt = 0,005 (terkontrol tarik)", "21.2.2")
    if sistem:
        r.tambah("Batang menerus", "min. 2 atas + 2 bawah", "",
                 "18.6.3.1" if sistem == 2 else "18.4.2.1")
    r.ringkas_min, r.ringkas_max = f"{nmin}D{f(db)}", f"{nmax}D{f(db)}"

    bersih = max(25, db, 4 / 3 * dagg)
    muat = floor((b - 2 * (selimut + ds) + bersih) / (db + bersih) + 1e-9)
    r.tambah("Muat per lapis", f"{max(muat, 0)} batang",
             f"spasi bersih ≥ {f(bersih, 1)} mm", "25.2.1")
    if nmax < nmin:
        r.catatan.append(f"Tidak ada jumlah D{f(db)} yang memenuhi min sekaligus maks. Ganti diameter atau penampang.")
    if muat < 2:
        r.catatan.append("Lebar balok tidak cukup untuk 2 batang dalam satu lapis.")
    elif nmin > muat * lapis:
        r.catatan.append(f"{nmin}D{f(db)} (minimum) tidak muat dalam {lapis} lapis.")
    elif nmax > muat * lapis:
        r.catatan.append(f"Dalam {lapis} lapis hanya muat {muat * lapis}D{f(db)}, "
                         f"lebih sedikit dari maksimum menurut kekuatan ({nmax}D{f(db)}).")

    # Sengkang
    if sistem == 2:
        s_ujung, ket, ps = min(d / 4, 6 * db, 150), "min(d/4; 6db; 150)", "18.6.4.4"
    elif sistem == 1:
        s_ujung, ket, ps = min(d / 4, 8 * db, 24 * ds, 300), "min(d/4; 8db; 24ds; 300)", "18.4.2.4"
    else:
        s_ujung, ket, ps = min(d / 2, 600), "min(d/2; 600), Vs ≤ 0,33√f'c·bw·d", "9.7.6.2.2"
    s_tengah = min(d / 2, 600)
    s_av = _baris_geser(r, "", b, fc, fyt, kaki, ds, _bulat_spasi(s_ujung), "9.6.3.3")
    r.tambah(f"s maks dari Av,min ({kaki}D{f(ds)})", f"{f(s_av)} mm", "Av / (Av,min/s)", "9.6.3.3")
    s1, s2 = _bulat_spasi(min(s_ujung, s_av)), _bulat_spasi(min(s_tengah, s_av))
    if sistem:
        r.tambah("► s maks ujung (2h)", f"{s1} mm", ket, ps)
        r.tambah("► s maks tengah bentang", f"{s2} mm", "min(d/2; 600)",
                 "9.7.6.2.2; " + ("18.6.4.6" if sistem == 2 else "18.4.2.5"))
        r.sengkang = f"{kaki}D{f(ds)}-{s1}/{s2}"
    else:
        r.tambah("► s maks sengkang", f"{s2} mm", ket, ps)
        r.sengkang = f"{kaki}D{f(ds)}-{s2}"

    panjang = None
    if ln:
        zona = 2 * h if sistem else 0
        if sistem:
            r.tambah("► Daerah sengkang rapat (2h)", f"{f(zona)} mm", f"2 × {f(h)}, dari muka kolom di kedua ujung",
                     "18.6.4.1" if sistem == 2 else "18.4.2.4")
            r.tambah("Sengkang pertama", "≤ 50 mm", "dari muka kolom", ps)
        panjang = letak_sengkang(ln, zona, s1 if sistem else s2, s2, 50)
        _baris_letak(r, panjang, s1)
        if sistem == 2:
            r.tambah("Sambungan lewatan", f"s ≤ {_bulat_spasi(min(d / 4, 100, s_av))} mm",
                     "hanya di luar 2h dari muka kolom; min(d/4; 100)", "18.6.3.3")
            r.tambah("Momen positif di muka kolom", "Mn+ ≥ ½ Mn−", "di penampang lain ≥ ¼ Mn maksimum", "18.6.3.2")
            if ln < 4 * d:
                r.catatan.append(f"ℓn = {f(ln)} mm kurang dari 4d = {f(4 * d)} mm (18.6.2.1).")

    r.gambar = dict(jenis="balok", b=b, h=h, selimut=selimut, db=db, ds=ds, kaki=kaki, lapis=lapis,
                    muat=muat, nmin=nmin, nmaks=nmax, natas=nmin if sistem == 2 else 2, sengkang=r.sengkang,
                    s1=s1 if sistem else s2, s2=s2, sistem=sistem, panjang=panjang)
    _cek_bahan(r, fc, fy, sistem, fyt)
    if sistem == 2 and b < min(0.3 * h, 250):
        r.catatan.append(f"b kurang dari {f(min(0.3 * h, 250))} mm (18.6.2.1).")
    if h > 900:
        r.catatan.append("h > 900 mm: perlu tulangan samping (9.7.2.3).")
    r.catatan.append("As berlaku untuk satu sisi tarik (atas atau bawah), tulangan tunggal, Pu < 0,10f'c·Ag.")
    r.catatan.append("Spasi sengkang adalah batas detailing; kebutuhan dari Vu dan Tu harus dihitung terpisah.")
    return r


# ------------------------------------------------------------------ KOLOM
def hitung_kolom(b, h=0, fc=30, fy=420, fyt=420, selimut=40, db=19, ds=10,
                 kaki_b=2, kaki_h=2, hx=350, nl=8, pu=0, dagg=20,
                 bulat=False, sistem=2, nama="Kolom", lu=0):
    """Kolom persegi b×h, atau bundar berdiameter b (bulat=True).

    kaki_b / kaki_h : jumlah kaki sengkang yang sejajar sisi b / sisi h
    hx              : jarak terbesar antar batang yang ditumpu lateral
    nl              : jumlah batang sekeliling inti yang ditumpu lateral
    lu              : tinggi bersih kolom untuk potongan memanjang; 0 = tidak dihitung
    """
    _cek_panjang(lu, "lu")
    if bulat:
        h = b
    _positif(b=b, h=h, fc=fc, fy=fy, fyt=fyt, selimut=selimut, db=db, ds=ds,
             kaki_b=kaki_b, kaki_h=kaki_h, hx=hx, dagg=dagg)
    if pu < 0:
        raise ValueError("Pu diisi sebagai gaya tekan (positif) atau 0.")
    ag = luas(b) if bulat else b * h
    bc, hc = b - 2 * selimut, h - 2 * selimut       # sisi luar ke sisi luar sengkang
    if min(bc, hc) <= 2 * (ds + db):
        raise ValueError("Inti kolom terlalu kecil. Periksa dimensi, selimut, dan diameter.")
    ach = luas(bc) if bulat else bc * hc
    ab, kecil = luas(db), min(b, h)

    r = Hasil(f"{nama} " + (f"Ø{f(b)}" if bulat else f"{f(b)}×{f(h)}"), 0, 0)
    r.tambah("Luas bruto Ag", f"{f(ag)} mm²", f"π/4 × {f(b)}²" if bulat else f"{f(b)} × {f(h)}")
    rmax, pasal = (0.06, "18.7.4.1") if sistem == 2 else (0.08, "10.6.1.1")
    r.as_min, r.as_max = 0.01 * ag, rmax * ag
    n_wajib = 6 if bulat and sistem == 2 else 4
    nmin = max(n_wajib, ceil(r.as_min / ab - 1e-9))
    nmax = floor(r.as_max / ab + 1e-9)
    if not bulat:                      # susunan simetris: jumlah genap
        nmin += nmin % 2
        nmax -= nmax % 2
    r.tambah("► Ast MINIMUM (1%)", f"{f(r.as_min)} mm²",
             f"0,01 × {f(ag)} → minimal {nmin}D{f(db)}", pasal)
    r.tambah(f"► Ast MAKSIMUM ({f(rmax * 100)}%)", f"{f(r.as_max)} mm²",
             f"{f(rmax, 2)} × {f(ag)} → maksimal {nmax}D{f(db)}", pasal)
    r.tambah("Ast bila disambung lewatan (saran 4%)", f"{f(0.04 * ag)} mm²", f"0,04 × {f(ag)}", "R10.6.1.1")
    r.tambah("Jumlah batang minimum", f"{n_wajib} batang", "", "18.7.4.2" if n_wajib == 6 else "10.7.3.1")
    r.ringkas_min, r.ringkas_max = f"{nmin}D{f(db)}", f"{nmax}D{f(db)}"

    bersih = max(40, 1.5 * db, 4 / 3 * dagg)
    nb = nh = 0
    if bulat:
        from math import asin
        muat = floor(pi / asin(min(1, (db + bersih) / (bc - 2 * ds - db))) + 1e-9)
    else:
        nb = floor((bc - 2 * ds + bersih) / (db + bersih) + 1e-9)
        nh = floor((hc - 2 * ds + bersih) / (db + bersih) + 1e-9)
        muat = 2 * (nb + nh) - 4 if min(nb, nh) >= 2 else 0
    r.tambah("Muat satu lapis keliling", f"{muat} batang", f"spasi bersih ≥ {f(bersih, 1)} mm", "25.2.3")
    if nmax < nmin:
        r.catatan.append(f"Tidak ada jumlah D{f(db)} yang memenuhi min sekaligus maks. Ganti diameter.")
    if muat < nmin:
        r.catatan.append(f"{nmin}D{f(db)} (minimum) tidak muat satu lapis di keliling. Pakai diameter lebih besar.")
    elif muat < nmax:
        r.catatan.append(f"Satu lapis keliling hanya muat {muat}D{f(db)}, lebih sedikit dari maksimum ({nmax}D{f(db)}).")

    # Spasi sengkang
    s_ikat = min(16 * db, 48 * ds, kecil)
    d = 0.8 * b if bulat else kecil - selimut - ds - db / 2
    s_geser = min(d / 2, 600)
    if sistem == 2:
        so = min(150, max(100, 100 + (350 - hx) / 3))
        s_ujung, ket, ps = min(kecil / 4, 6 * db, so), f"min(dim/4; 6db; so = {f(so)})", "18.7.5.3"
        s_tengah, ket2, ps2 = min(6 * db, 150, s_ikat), "min(6db; 150)", "18.7.5.5"
    elif sistem == 1:
        s_tengah, ket2, ps2 = min(s_ikat, s_geser), "min(16db; 48ds; dim; d/2; 600)", "25.7.2.1; 10.7.6.5.2"
        s_ujung = min(8 * db, 24 * ds, kecil / 2, 300, s_tengah)    # ujung tidak lebih jarang dari tengah
        ket, ps = "min(8db; 24ds; dim/2; 300; s tengah)", "18.4.3.3"
    else:
        s_ujung = s_tengah = min(s_ikat, s_geser)
        ket = ket2 = "min(16db; 48ds; dim; d/2; 600)"
        ps = ps2 = "25.7.2.1; 10.7.6.5.2"

    # Geser minimum/maksimum: kaki sejajar h menahan geser arah h dengan bw = b
    sb = _bulat_spasi(s_ujung)
    if bulat:
        s_av = _baris_geser(r, "", b, fc, fyt, 2, ds, sb, "10.6.2.2; 22.5.2.2")
    else:
        s_av = min(_baris_geser(r, " (kaki ∥ h)", b, fc, fyt, kaki_h, ds, sb, "10.6.2.2"),
                   _baris_geser(r, " (kaki ∥ b)", h, fc, fyt, kaki_b, ds, sb, "10.6.2.2"))
    s_ujung, s_tengah = min(s_ujung, s_av), min(s_tengah, s_av)

    # Pengekangan SRPMK
    if sistem == 2:
        fyk = min(fyt, 700)
        aksial_tinggi = pu * 1000 > 0.3 * ag * fc or fc > 70
        kf = max(1.0, fc / 175 + 0.6)
        if bulat:
            suku = [0.45 * (ag / ach - 1) * fc / fyk, 0.12 * fc / fyk]
            if aksial_tinggi:
                suku.append(0.35 * kf * pu * 1000 / (fyk * ach))
            rs = max(suku)
            s_kekang = 4 * luas(ds) / (rs * bc)
            r.tambah("ρs pengekang minimum", f(rs, 5), "maks[" + "; ".join(f(x, 5) for x in suku) + "]", "18.7.5.4")
        else:
            suku = [0.3 * (ag / ach - 1) * fc / fyk, 0.09 * fc / fyk]
            if aksial_tinggi:
                if nl <= 2:
                    raise ValueError("nl (batang ditumpu lateral) harus lebih dari 2.")
                suku.append(0.2 * kf * nl / (nl - 2) * pu * 1000 / (fyk * ach))
            ras = max(suku)
            r.tambah("Ash/(s·bc) minimum", f(ras, 5), "maks[" + "; ".join(f(x, 5) for x in suku) + "]", "18.7.5.4")
            r.tambah("Ash/s minimum (kaki ∥ h)", f"{f(ras * bc, 3)} mm²/mm", f"{f(ras, 5)} × bc {f(bc)}", "18.7.5.4")
            r.tambah("Ash/s minimum (kaki ∥ b)", f"{f(ras * hc, 3)} mm²/mm", f"{f(ras, 5)} × bc {f(hc)}", "18.7.5.4")
            s_kekang = min(kaki_h * luas(ds) / (ras * bc), kaki_b * luas(ds) / (ras * hc))
        r.tambah("s maks dari pengekangan", f"{f(s_kekang)} mm", f"sengkang D{f(ds)} terpasang", "18.7.5.4")
        s_ujung = min(s_ujung, s_kekang)
        if s_kekang < 75:
            r.catatan.append(f"Pengekangan menuntut s = {f(s_kekang)} mm (terlalu rapat). "
                             + ("Perbesar ds." if bulat else "Tambah kaki sengkang atau perbesar ds."))
        if kecil < 300 or kecil / max(b, h) < 0.4:
            r.catatan.append("Dimensi tidak memenuhi 18.7.2.1 (sisi ≥ 300 mm, rasio ≥ 0,4).")
        hx_maks = 200 if aksial_tinggi and not bulat else 350
        if not bulat:
            r.tambah("hx maksimum", f"{hx_maks} mm", f"hx diisi {f(hx)} mm", "18.7.5.2")
            if hx > hx_maks:
                r.catatan.append(f"hx = {f(hx)} mm melebihi {hx_maks} mm (18.7.5.2).")

    s1, s2 = _bulat_spasi(s_ujung), _bulat_spasi(s_tengah)
    if sistem == 2:
        if bulat:
            r.tambah("► ρs perlu / terpasang", f"{f(rs, 5)} / {f(4 * luas(ds) / (bc * s1), 5)}",
                     f"terpasang 4 × {f(luas(ds), 1)}/({f(bc)} × {s1})", "18.7.5.4")
        else:
            for arah, kaki, lebar in (("h", kaki_h, bc), ("b", kaki_b, hc)):
                r.tambah(f"► Ash perlu / terpasang (kaki ∥ {arah})",
                         f"{f(ras * s1 * lebar)} / {f(kaki * luas(ds))} mm²",
                         f"perlu {f(ras, 5)} × {s1} × {f(lebar)}; terpasang {kaki}D{f(ds)}", "18.7.5.4")
    if sistem:
        r.tambah("► s maks ujung (ℓo)", f"{s1} mm", ket + (" dan Ash" if sistem == 2 else ""), ps)
        r.tambah("► s maks tengah", f"{s2} mm", ket2, ps2)
        r.sengkang = f"D{f(ds)}-{s1}/{s2}"
    else:
        r.tambah("► s maks sengkang", f"{s1} mm", ket, ps)
        r.sengkang = f"D{f(ds)}-{s1}"

    panjang = None
    if lu:
        zona = max(b, h, lu / 6, 450) if sistem else 0
        if sistem:
            r.tambah("► Panjang daerah rapat ℓo", f"{f(zona)} mm", f"maks({f(max(b, h))}; {f(lu)}/6; 450), di kedua ujung",
                     "18.7.5.1" if sistem == 2 else "18.4.3.3")
        r.tambah("Sengkang pertama", f"≤ {f(s1 / 2, 1)} mm", "s ujung/2, dari muka joint",
                 "18.4.3.4" if sistem == 1 else "10.7.6.2")
        panjang = letak_sengkang(lu, zona, s1, s2, min(50, s1 / 2))
        _baris_letak(r, panjang, s1)
        if sistem == 2:
            r.tambah("Sambungan lewatan", f"s ≤ {min(sb, s2)} mm", "hanya di daerah tengah tinggi kolom", "18.7.4.3; 18.7.5.3")
    r.gambar = dict(jenis="kolom", b=b, h=h, selimut=selimut, db=db, ds=ds, bulat=bulat, muat=muat,
                    nb=nb, nh=nh, kaki_b=kaki_b, kaki_h=kaki_h, nmin=nmin, nmaks=nmax, sengkang=r.sengkang,
                    s1=s1, s2=s2, sistem=sistem, panjang=panjang)
    _cek_bahan(r, fc, fy, sistem, fyt)
    r.catatan.append("Spasi sengkang adalah batas detailing; kebutuhan dari Vu harus dihitung terpisah.")
    return r


# ------------------------------------------------------------------ PELAT
PANDUAN_LAPIS = """KAPAN PELAT 1 LAPIS, KAPAN 2 LAPIS
(1 lapis = satu jaring dua arah di satu muka; 2 lapis = jaring atas dan jaring bawah)

SNI 2847:2019 tidak menetapkan batas tebal untuk pelat dua lapis. Penentunya adalah muka mana yang tertarik.

BOLEH 1 LAPIS, bila semua terpenuhi:
• Hanya satu muka yang tertarik pada semua kombinasi beban: lapangan (jaring bawah) atau kantilever (jaring atas).
• As perlu tidak melebihi As maksimum, sehingga tidak butuh tulangan tekan.
• Bukan daerah tumpuan menerus, tepi monolit, atau sudut luar.

HARUS 2 LAPIS, bila salah satu terjadi:
• Momen dapat berbalik arah, sehingga kedua muka tertarik (7.7.3.1, 7.6.1.1, 8.6.1.1).
• Tumpuan menerus: atas untuk momen negatif, bawah terusan dari lapangan (7.7.3.8.2 pelat satu arah; 8.7.4.1.3 dan 8.7.4.2.1 pelat tanpa balok).
• Tepi yang menyatu dengan balok atau dinding (8.7.4.1.1 pelat dua arah).
• Sudut luar pelat dua arah di atas dinding atau balok tepi kaku (8.7.3.1).
• Lajur kolom pelat tanpa balok pada SRPMM: ≥ ¼ tulangan atas tumpuan menerus sepanjang bentang, juga di lapangan (18.4.5.4).
• As perlu melebihi As maksimum dan tebal tidak bisa ditambah.

DISARANKAN 2 LAPIS (praktik, bukan kewajiban pasal pelat):
• Tebal lebih dari 250 mm. Angka ini batas untuk dinding (11.7.2.3), dipakai sebagai analogi.
• Pelat dua arah tanpa balok dengan ℓn/h < 15, pelat transfer, podium, rakit (R8.7.4.1.3)."""


def lapis_pelat(daerah, dua_arah, tanpa_balok, bolak_balik, h):
    """-> (status, muka tarik {'atas','bawah'}, muka lain yang ikut dipasang, alasan, pasal)

    status: 1 = boleh satu lapis, 2 = wajib dua lapis, 1.5 = dua lapis disarankan
    """
    ps_min = "8.6.1.1" if dua_arah else "7.6.1.1"
    if daerah == 3:
        if not dua_arah:
            raise ValueError("Daerah 'Sudut luar' hanya berlaku untuk pelat dua arah (8.7.3).")
        return 2, {"atas", "bawah"}, set(), "sudut: atas dan bawah untuk Mu yang sama", "8.7.3.1; 8.7.3.1.2"
    if bolak_balik:
        return 2, {"atas", "bawah"}, set(), "momen berbalik arah: kedua muka tertarik", "7.7.3.1; " + ps_min
    if daerah == 1:
        if not dua_arah:
            return 2, {"atas"}, {"bawah"}, "atas momen negatif + bawah ≥ ¼ As lapangan", ps_min + "; 7.7.3.8.2"
        if tanpa_balok:
            return 2, {"atas"}, {"bawah"}, "atas momen negatif + bawah menerus", ps_min + "; 8.7.4.1.3; 8.7.4.2.1"
        return 1.5, {"atas"}, {"bawah"}, "atas wajib (momen negatif); bawah diteruskan (praktik)", ps_min
    if daerah == 2:
        return (2, {"atas"}, {"bawah"}, "atas momen negatif + bawah diteruskan ke tepi",
                ps_min + ("; 8.7.4.1.1" if dua_arah else "; 7.7.3.8.2"))
    muka = "atas" if daerah == 4 else "bawah"
    lain = "bawah" if daerah == 4 else "atas"
    if h > 250:
        return 1.5, {muka}, {lain}, "tebal > 250 mm: saran praktik, bukan pasal pelat", ps_min
    return 1, {muka}, set(), f"hanya muka {muka} yang tertarik", ps_min


def hitung_pelat(h, fc, fy, selimut=20, db=10, dua_arah=True, nama="Pelat",
                 daerah=0, tanpa_balok=False, bolak_balik=False):
    """Per meter lebar. daerah = indeks DAERAH. Pelat dua arah memakai d lapis dalam."""
    _positif(h=h, fc=fc, fy=fy, selimut=selimut, db=db)
    b, ab = 1000.0, luas(db)
    d1 = h - selimut - db / 2
    d2 = d1 - db
    d = d2 if dua_arah else d1          # dua arah: lapis dalam menentukan As maks
    if d <= 0:
        raise ValueError("Tinggi efektif d ≤ 0. Periksa tebal, selimut, dan diameter.")

    r = Hasil(f"{nama} t={f(h)}", 0, 0, "mm²/m")
    r.tambah("Tinggi efektif d", f"{f(d, 1)} mm",
             f"{f(h)} − {f(selimut)} − {f(db)}/2" + (f" − {f(db)} (lapis dalam)" if dua_arah else ""))
    ps_min, ps_max = ("8.6.1.1", "8.3.3.1") if dua_arah else ("7.6.1.1", "7.3.3.1")
    rho = rasio_susut(fy)
    r.as_min = rho * b * h
    r.as_max = as_dari_regangan(b, d, fc, fy, 0.004)
    r.tambah("β1", f(beta1(fc), 3), f"f'c = {f(fc, 1)} MPa", "22.2.2.4.3")

    fs = 2 / 3 * fy
    retak = min(380 * 280 / fs - 2.5 * selimut, 300 * 280 / fs)
    if dua_arah:
        s_det, ket, ps_s = min(2 * h, 450), "min(2h; 450) penampang kritis", "8.7.2.2"
    else:
        s_det, ket, ps_s = min(3 * h, 450, retak), f"min(3h; 450; retak {f(retak)})", "7.7.2.3; 24.3.2"
    s_as = ab * b / r.as_min
    s_max = _bulat_spasi(min(s_det, s_as))
    s_rapat = ceil(ab * b / r.as_max / 5 - 1e-9) * 5
    r.tambah("► As MINIMUM", f"{f(r.as_min)} mm²/m",
             f"{f(rho, 5)} × 1000 × {f(h)} → D{f(db)}-{s_max}", ps_min)
    r.tambah("► As MAKSIMUM", f"{f(r.as_max)} mm²/m",
             f"εt = 0,004: 0,85 × {f(fc, 1)} × {f(beta1(fc), 3)} × (3/7 × {f(d, 1)}) × 1000/{f(fy)}", ps_max)
    r.tambah("As agar ϕ = 0,90 (saran)", f"{f(as_dari_regangan(b, d, fc, fy, 0.005))} mm²/m",
             "As pada εt = 0,005 (terkontrol tarik)", "21.2.2")
    r.tambah("Spasi maks. detailing", f"{f(s_det)} mm", ket, ps_s)
    r.tambah(f"Spasi maks. dari As,min (D{f(db)})", f"{f(s_as)} mm", f"{f(ab, 1)} × 1000/{f(r.as_min)}", ps_min)
    r.tambah("► Spasi terjarang", f"D{f(db)}-{s_max}", f"As = {f(ab * b / s_max)} mm²/m", ps_s)
    s_bersih = max(25, db) + db
    s_terapat = max(s_rapat, ceil(s_bersih / 5) * 5)
    r.tambah("► Spasi terapat", f"D{f(db)}-{s_terapat}",
             "dari As maks dan spasi bersih ≥ maks(25; db)", ps_max + "; 25.2.1")
    r.ringkas_min, r.ringkas_max = f"D{f(db)}-{s_max}", f"D{f(db)}-{s_terapat}"
    r.gambar = dict(jenis="pelat", b=b, h=h, selimut=selimut, db=db, ds=0, dua_arah=dua_arah,
                    nmin=0, nmaks=0, s_min=s_max, s_maks=s_terapat, s_susut=0)
    if not dua_arah:
        s_sus = _bulat_spasi(min(5 * h, 450, s_as))
        r.tambah("Tulangan susut (arah tegak lurus)", f"{f(r.as_min)} mm²/m", f"{f(rho, 5)} × 1000 × {f(h)}", "24.4.3.2")
        r.tambah("► Spasi tulangan susut", f"D{f(db)}-{s_sus}", "min(5h; 450; dari As)", "24.4.3.3")
        r.gambar["s_susut"] = s_sus

    # Satu atau dua lapis
    status, tarik, lain, alasan, ps = lapis_pelat(daerah, dua_arah, tanpa_balok, bolak_balik, h)
    muka1 = next(iter(tarik)).upper()
    teks = {1: f"1 lapis BOLEH ({muka1})", 1.5: "2 lapis DISARANKAN", 2: "2 lapis WAJIB"}[status]
    r.tambah("► Jumlah lapis tulangan", teks, f"{DAERAH[daerah]}: {alasan}", ps)
    for muka in ("atas", "bawah"):
        if muka in tarik:
            r.tambah(f"As minimum muka {muka}", f"{f(r.as_min)} mm²/m", f"muka tarik → D{f(db)}-{s_max}", ps_min)
        elif muka in lain:
            r.tambah(f"Tulangan muka {muka}", "terusan / praktik",
                     "≥ ¼ As momen positif maksimum" if "7.7.3.8.2" in ps else "bukan muka tarik", ps.split("; ")[-1])
    h2 = 2 * selimut + 4 * db + 25
    muat2 = h >= h2
    r.tambah("Tebal minimum agar muat 2 lapis", f"{f(h2)} mm",
             f"2×{f(selimut)} + 4×{f(db)} + 25 → " + ("muat" if muat2 else "TIDAK muat"), "25.2.2")
    if tanpa_balok and status == 1 and daerah == 0:
        r.catatan.append("Bila pelat tanpa balok ini bagian dari SRPMM, lajur kolom tetap perlu jaring atas "
                         "di lapangan (18.4.5.4).")
    if status > 1 and not muat2:
        r.catatan.append(f"Perlu 2 lapis tetapi tebal {f(h)} mm < {f(h2)} mm. Tebalkan pelat atau perkecil diameter.")
    r.gambar.update(tarik=sorted(tarik), lain=sorted(lain))
    r.lapis = teks
    r.panduan = PANDUAN_LAPIS

    if r.as_max < r.as_min:
        r.catatan.append("As maks < As min. Tebal pelat atau mutu beton tidak memadai.")
    _cek_bahan(r, fc, fy, 0)
    r.catatan.append("As berlaku per arah dan per muka tarik, untuk lebar 1 m.")
    r.catatan.append("Spasi bersih terhadap (4/3)dagg (25.2.1) perlu dicek sesuai agregat yang dipakai.")
    return r
