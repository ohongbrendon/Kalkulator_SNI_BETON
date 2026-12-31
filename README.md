# Kalkulator Tulangan Beton SNI 2847:2019

Aplikasi desktop dan halaman web untuk menghitung **tulangan minimum dan maksimum** balok, kolom, dan pelat beton bertulang. Setiap hasil disertai rumus, substitusi angka, dan nomor pasal SNI 2847:2019 beserta halamannya.

![Tampilan balok](docs/balok.png)

## Fitur

- **Balok:** As min/maks, jumlah batang, sengkang, dan spasi maksimum
- **Kolom persegi dan bundar:** Ast min/maks, sengkang, serta pengekangan SRPMK
- **Pelat satu arah dan dua arah:** As min/maks, spasi, dan penentuan tulangan 1 lapis atau 2 lapis
- Sistem rangka SRPMB, SRPMM, dan SRPMK
- Gambar penampang berskala untuk susunan minimum dan maksimum
- Potongan memanjang balok dan kolom: daerah sengkang rapat (2h dan ℓo), jumlah sengkang, dan daerah sambungan lewatan
- Ash perlu dibanding Ash terpasang untuk kolom SRPMK
- Daftar banyak penampang yang dapat disimpan ke CSV

| Kolom | Pelat |
|---|---|
| ![Tampilan kolom](docs/kolom.png) | ![Tampilan pelat](docs/pelat.png) |

## Cara memakai

**Di browser, komputer atau HP:** unduh [index.html](index.html), lalu buka. Halaman ini satu file, berjalan tanpa internet, dan data yang diisi hanya tersimpan di browser Anda.

**Windows, tanpa Python:** unduh `Kalkulator_SNI_Beton.exe` dari halaman [Releases](../../releases), lalu klik dua kali. File ini tidak bertanda tangan digital, sehingga Windows mungkin menampilkan peringatan.

**Dari kode sumber:** perlu Python 3.10 atau lebih baru. Tidak ada pustaka tambahan.

```
python kalkulator_sni.py
```

**Sebagai modul Python:**

```python
from sni2847 import hitung_balok

r = hitung_balok(b=300, h=500, fc=30, fy=420, db=19, sistem=2)  # 0 SRPMB, 1 SRPMM, 2 SRPMK
print(round(r.as_min, 1), round(r.as_max, 1))   # 440.5 2873.7 (mm²)
print(r.ringkas_min, r.ringkas_max)             # 2D19 10D19
for b in r.baris:
    print(b.uraian, b.nilai, b.rumus, b.pasal)
```

Satuan: mm, mm², MPa; Pu dalam kN.

## Pasal utama

| Komponen | Minimum | Maksimum |
|---|---|---|
| Balok | 9.6.1.2 | 9.3.3.1 (εt ≥ 0,004); SRPMK 18.6.3.1 (ρ ≤ 0,025) |
| Kolom | 10.6.1.1 (1% Ag) | 10.6.1.1 (8% Ag); SRPMK 18.7.4.1 (6% Ag) |
| Pelat | 7.6.1.1, 8.6.1.1 | 7.3.3.1, 8.3.3.1 (εt ≥ 0,004) |

| Detailing SRPMK | Balok | Kolom |
|---|---|---|
| Daerah sengkang rapat | 18.6.4.1 (2h) | 18.7.5.1 (ℓo) |
| Spasi sengkang | 18.6.4.4, 18.6.4.6 | 18.7.5.3, 18.7.5.5 |
| Pengekang Ash | - | 18.7.5.4 |
| Sambungan lewatan | 18.6.3.3 | 18.7.4.3 |

Daftar lengkapnya ada di `PASAL` dalam [sni2847.py](sni2847.py).

## Batasan

- Hasilnya adalah **batas menurut pasal**, bukan kebutuhan tulangan dari Mu, Vu, Tu, atau interaksi Pu-Mu.
- Berlaku untuk beton normal nonprategang. As maksimum balok dan pelat dihitung sebagai tulangan tunggal.
- Potongan memanjang memakai tulangan minimum. Panjang penyaluran, panjang sambungan, dan titik henti batang belum dihitung.
- Kolom bundar memakai sengkang bundar; tulangan spiral belum didukung.
- SNI tidak menetapkan batas tebal untuk pelat 2 lapis. Saran 2 lapis pada tebal lebih dari 250 mm adalah analogi dari aturan dinding (11.7.2.3).
- Pers. 22.5.1.2 pada naskah SNI yang dirujuk tercetak 0,066√f'c. Program memakai 0,66√f'c sesuai ACI 318M-14.

**Penafian:** program ini alat bantu dan tidak menggantikan SNI maupun penilaian perencana. Periksa hasilnya terhadap dokumen resmi sebelum dipakai. Proyek ini tidak berafiliasi dengan BSN, dan naskah SNI tidak disertakan karena dilindungi hak cipta.

## Pengembangan

| File | Isi |
|---|---|
| `sni2847.py` | Rumus dan daftar pasal, tanpa tampilan |
| `gambar.py` | Penyusunan batang, gambar penampang, dan potongan memanjang |
| `kalkulator_sni.py` | Tampilan aplikasi |
| `index.html` | Versi web: hitungan, gambar, dan tampilan dalam satu file |
| `test_sni2847.py` | Pengujian terhadap hitungan tangan |
| `test_html.py` | Membandingkan hasil `index.html` dengan versi Python (memakai Edge atau Chrome) |

```
python -m unittest
```

Rumus ada di dua tempat, yaitu `sni2847.py` dan `index.html`. Bila salah satunya diubah, ubah juga yang lain; `test_html.py` gagal bila hasilnya berbeda.

Pengujian berjalan otomatis pada setiap push ke `main` dan pull request. Untuk merilis exe baru, dorong tag versi:

```
git tag v1.0.0
git push origin v1.0.0
```

Bila menemukan kesalahan hitungan, buat *issue* dengan data masukan, hasil program, hasil yang seharusnya, dan pasal acuannya.

## Lisensi

[MIT](LICENSE). Lisensi ini berlaku untuk kode program, bukan untuk naskah SNI.
