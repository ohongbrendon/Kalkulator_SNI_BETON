"""Kalkulator tulangan min/maks SNI 2847:2019 - tampilan.

Jalankan:  python kalkulator_sni.py
Hanya memakai pustaka bawaan Python.
"""
import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from gambar import lukis, lukis_panjang
from sni2847 import DAERAH, PASAL, SISTEM, f, hitung_balok, hitung_kolom, hitung_pelat

# (kunci, label, nilai awal)
MEDAN = {
    "Balok": [
        ("nama", "Nama", "B1"), ("b", "Lebar b (mm)", "300"), ("h", "Tinggi h (mm)", "500"),
        ("fc", "f'c (MPa)", "30"), ("fy", "fy longitudinal (MPa)", "420"),
        ("fyt", "fyt sengkang (MPa)", "420"), ("selimut", "Selimut bersih (mm)", "40"),
        ("db", "D longitudinal (mm)", "19"), ("ds", "D sengkang (mm)", "10"),
        ("kaki", "Jumlah kaki sengkang", "2"), ("lapis", "Lapis tulangan (1/2)", "1"),
        ("dagg", "Agregat maks. (mm)", "20"), ("bf", "bf sayap tertarik* (mm)", "0"),
        ("ln", "Bentang bersih ℓn (mm)", "6000"),
    ],
    "Kolom": [
        ("nama", "Nama", "K1"), ("b", "Lebar b / diameter (mm)", "500"), ("h", "Tinggi h (mm)", "500"),
        ("fc", "f'c (MPa)", "30"), ("fy", "fy longitudinal (MPa)", "420"),
        ("fyt", "fyt sengkang (MPa)", "420"), ("selimut", "Selimut bersih (mm)", "40"),
        ("db", "D longitudinal (mm)", "22"), ("ds", "D sengkang (mm)", "13"),
        ("kaki_b", "Kaki sengkang ∥ b", "4"), ("kaki_h", "Kaki sengkang ∥ h", "4"),
        ("hx", "hx (mm)", "200"), ("nl", "Batang ditumpu lateral nl", "12"),
        ("pu", "Pu tekan (kN)", "0"), ("dagg", "Agregat maks. (mm)", "20"),
        ("lu", "Tinggi bersih ℓu (mm)", "3500"),
    ],
    "Pelat": [
        ("nama", "Nama", "S1"), ("h", "Tebal (mm)", "120"), ("fc", "f'c (MPa)", "30"),
        ("fy", "fy (MPa)", "420"), ("selimut", "Selimut bersih (mm)", "20"),
        ("db", "D tulangan (mm)", "10"),
    ],
}
BULAT = {"kaki", "lapis", "kaki_b", "kaki_h", "nl"}
KET = {
    "Balok": "* Isi bf hanya untuk balok statis tertentu (mis. kantilever) dengan sayap tertarik. Selain itu 0.",
    "Kolom": "hx, nl, dan Pu hanya dipakai untuk SRPMK. Bila Pu = 0, suku (c)/(f) Tabel 18.7.5.4 tidak dihitung.",
    "Pelat": "Hasil per meter lebar, per arah. 1 lapis = satu jaring di satu muka; 2 lapis = jaring atas dan bawah.",
}
KOLOM_REKAP = ("Penampang", "Sistem / tipe", "f'c / fy", "As min", "As maks", "Min", "Maks", "Sengkang / lapis")


def angka(teks, label, bulat=False):
    try:
        v = float(teks.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{label}: '{teks}' bukan angka.") from None
    if not abs(v) < 1e9:
        raise ValueError(f"{label}: nilai tidak wajar.")
    if bulat:
        if v != int(v):
            raise ValueError(f"{label}: harus bilangan bulat.")
        return int(v)
    return v


class Aplikasi(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kalkulator Tulangan Min/Maks - SNI 2847:2019")
        self.geometry(f"{min(1480, self.winfo_screenwidth() - 40)}x{min(800, self.winfo_screenheight() - 90)}")
        self.minsize(1000, 640)
        self.isian, self.pilihan = {}, {}
        self.daftar = []            # [(baris rekap, Hasil)]
        self.hasil = None

        kiri = ttk.Frame(self, padding=8)
        kiri.pack(side="left", fill="y")
        kanan = ttk.Frame(self, padding=(0, 8, 8, 8))
        kanan.pack(side="left", fill="both", expand=True)

        self.tab = ttk.Notebook(kiri)
        self.tab.pack(fill="x")
        for jenis in MEDAN:
            self._buat_form(jenis)
        self.tab.bind("<<NotebookTabChanged>>", lambda _e: self.hitung(diam=True))
        ttk.Button(kiri, text="Hitung  (Enter)", command=self.hitung).pack(fill="x", pady=(8, 2))
        ttk.Button(kiri, text="Tambah ke daftar", command=self.tambah).pack(fill="x", pady=2)
        self.bind("<Return>", lambda _e: self.hitung())

        self.judul = ttk.Label(kanan, font=("Segoe UI", 13, "bold"))
        self.judul.pack(anchor="w")
        atas = ttk.Frame(kanan)
        atas.pack(fill="both", expand=True)
        panel = ttk.Frame(atas, padding=(8, 0, 0, 0))
        panel.pack(side="right", fill="y")
        self.mode = tk.IntVar(value=0)
        pilih = ttk.Frame(panel)
        pilih.pack()
        ttk.Label(pilih, text="Gambar:").pack(side="left")
        for i, t in enumerate(("Minimum", "Maksimum", "Memanjang")):
            ttk.Radiobutton(pilih, text=t, variable=self.mode, value=i, command=self.lukis).pack(side="left", padx=4)
        self.kanvas = tk.Canvas(panel, width=330, height=300, background="white",
                                highlightthickness=1, highlightbackground="#bbbbbb")
        self.kanvas.pack(fill="both", expand=True)
        self.kanvas.bind("<Configure>", lambda _e: self.lukis())
        self.tabel = self._tabel(atas, ("Uraian", "Nilai", "Rumus / substitusi", "Pasal"),
                                 (225, 160, 320, 130), 12)
        self.tabel.tag_configure("utama", background="#dcebf7", foreground="#10324a",
                                 font=("Segoe UI", 9, "bold"))
        self.tabel.bind("<<TreeviewSelect>>", self._pilih_baris)

        ttk.Label(kanan, text="Isi pasal dan catatan (klik baris untuk melihat pasalnya saja)").pack(anchor="w", pady=(6, 0))
        bingkai = ttk.Frame(kanan)
        bingkai.pack(fill="x")
        self.teks = tk.Text(bingkai, height=8, wrap="word", font=("Segoe UI", 9), state="disabled")
        gulir = ttk.Scrollbar(bingkai, command=self.teks.yview)
        self.teks.configure(yscrollcommand=gulir.set)
        gulir.pack(side="right", fill="y")
        self.teks.pack(side="left", fill="x", expand=True)

        bar = ttk.Frame(kanan)
        bar.pack(fill="x", pady=(8, 0))
        ttk.Label(bar, text="Daftar penampang", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(bar, text="Simpan CSV", command=self.simpan).pack(side="right")
        ttk.Button(bar, text="Hapus terpilih", command=self.hapus).pack(side="right", padx=4)
        self.rekap = self._tabel(kanan, KOLOM_REKAP, (110, 190, 80, 100, 100, 75, 75, 160), 4)
        self.rekap.bind("<<TreeviewSelect>>", self._pilih_rekap)
        self.hitung(diam=True)

    def _tabel(self, induk, kolom, lebar, tinggi):
        w = ttk.Frame(induk)
        w.pack(fill="both", expand=True)
        t = ttk.Treeview(w, columns=kolom, show="headings", height=tinggi)
        for k, l in zip(kolom, lebar):
            t.heading(k, text=k, anchor="w")
            t.column(k, width=l, anchor="w")
        g = ttk.Scrollbar(w, command=t.yview)
        t.configure(yscrollcommand=g.set)
        g.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        return t

    def _buat_form(self, jenis):
        fr = ttk.Frame(self.tab, padding=8)
        self.tab.add(fr, text=f"  {jenis}  ")
        self.isian[jenis], self.pilihan[jenis] = {}, {}
        menu = {
            "Balok": [("sistem", "Sistem rangka", SISTEM, 2)],
            "Kolom": [("sistem", "Sistem rangka", SISTEM, 2), ("bentuk", "Bentuk", ("Persegi", "Bundar"), 0)],
            "Pelat": [("tipe", "Tipe", ("Satu arah", "Dua arah", "Dua arah tanpa balok"), 1),
                      ("daerah", "Daerah ditinjau", DAERAH, 0),
                      ("bolak", "Momen berbalik arah", ("Tidak", "Ya"), 0)],
        }[jenis]
        n = 0
        for kunci, label, opsi, awal in menu:
            ttk.Label(fr, text=label).grid(row=n, column=0, sticky="w", pady=2)
            c = ttk.Combobox(fr, values=opsi, state="readonly", width=21)
            c.current(awal)
            c.grid(row=n, column=1, pady=2)
            c.bind("<<ComboboxSelected>>", lambda _e: self.hitung())
            self.pilihan[jenis][kunci] = c
            n += 1
        for kunci, label, awal in MEDAN[jenis]:
            ttk.Label(fr, text=label).grid(row=n, column=0, sticky="w", pady=2, padx=(0, 8))
            e = ttk.Entry(fr, width=21)
            e.insert(0, awal)
            e.grid(row=n, column=1, pady=2)
            self.isian[jenis][kunci] = e
            n += 1
        ttk.Label(fr, text=KET[jenis], wraplength=300, foreground="#555").grid(
            row=n, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def _hitung(self):
        jenis = self.tab.tab(self.tab.select(), "text").strip()
        arg = {}
        for kunci, label, _ in MEDAN[jenis]:
            teks = self.isian[jenis][kunci].get()
            if kunci == "nama":
                arg[kunci] = teks.strip() or jenis
            else:
                arg[kunci] = angka(teks, label, kunci in BULAT)
        pil = {k: c.current() for k, c in self.pilihan[jenis].items()}
        if jenis == "Balok":
            r = hitung_balok(sistem=pil["sistem"], **arg)
        elif jenis == "Kolom":
            r = hitung_kolom(sistem=pil["sistem"], bulat=pil["bentuk"] == 1, **arg)
        else:
            r = hitung_pelat(dua_arah=pil["tipe"] > 0, tanpa_balok=pil["tipe"] == 2,
                             daerah=pil["daerah"], bolak_balik=pil["bolak"] == 1, **arg)
        tipe = self.pilihan[jenis]["tipe" if jenis == "Pelat" else "sistem"].get()
        if jenis == "Pelat":
            tipe += f", {self.pilihan[jenis]['daerah'].get().lower()}"
        rekap = (r.judul, tipe, f"{f(arg['fc'], 1)} / {f(arg['fy'])}", f"{f(r.as_min)} {r.satuan}",
                 f"{f(r.as_max)} {r.satuan}", r.ringkas_min, r.ringkas_max, r.lapis or r.sengkang)
        return rekap, r

    def hitung(self, diam=False):
        try:
            rekap, r = self._hitung()
        except ValueError as e:
            # Jangan biarkan hasil lama tampil untuk masukan yang salah.
            self.hasil = None
            self.tabel.delete(*self.tabel.get_children())
            self.judul["text"] = "Masukan belum benar"
            self._tulis(str(e))
            self.lukis()
            if not diam:
                messagebox.showerror("Masukan salah", str(e))
            return None
        self.tampilkan(r)
        return rekap, r

    def lukis(self):
        g = self.hasil.gambar if self.hasil else None
        if self.mode.get() == 2:
            lukis_panjang(self.kanvas, g)
        else:
            lukis(self.kanvas, g, self.mode.get() == 1)

    def tampilkan(self, r):
        self.hasil = r
        self.lukis()
        self.judul["text"] = f"{r.judul}   |   As {f(r.as_min)} s.d. {f(r.as_max)} {r.satuan}"
        self.tabel.delete(*self.tabel.get_children())
        for i, b in enumerate(r.baris):
            self.tabel.insert("", "end", iid=str(i), values=(b.uraian, b.nilai, b.rumus, b.pasal),
                              tags=("utama",) if b.uraian.startswith("►") else ())
        self._tulis("CATATAN\n" + "\n".join("• " + c for c in r.catatan)
                    + ("\n\n" + r.panduan if r.panduan else "")
                    + "\n\nPASAL YANG DIPAKAI\n" + self._isi_pasal(r.pasal_dipakai()))

    @staticmethod
    def _isi_pasal(kunci):
        return "\n".join(f"{k} (hlm. {PASAL[k][0]}): {PASAL[k][1]}" for k in kunci)

    def _tulis(self, isi):
        self.teks.configure(state="normal")
        self.teks.delete("1.0", "end")
        self.teks.insert("1.0", isi)
        self.teks.configure(state="disabled")

    def _pilih_baris(self, _e):
        pilih = self.tabel.selection()
        if pilih and self.hasil:
            p = self.hasil.baris[int(pilih[0])].pasal
            if p:
                self._tulis(self._isi_pasal(p.split("; ")))

    def tambah(self):
        h = self.hitung()
        if h:
            self.daftar.append(h)
            self._segarkan()

    def _segarkan(self):
        self.rekap.delete(*self.rekap.get_children())
        for i, (baris, _) in enumerate(self.daftar):
            self.rekap.insert("", "end", iid=str(i), values=baris)

    def _pilih_rekap(self, _e):
        pilih = self.rekap.selection()
        if pilih:
            self.tampilkan(self.daftar[int(pilih[0])][1])

    def hapus(self):
        for i in sorted(map(int, self.rekap.selection()), reverse=True):
            del self.daftar[i]
        self._segarkan()

    def simpan(self):
        if not self.daftar:
            messagebox.showinfo("Daftar kosong", "Tambahkan penampang ke daftar terlebih dahulu.")
            return
        nama = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                            initialfile="rekap_tulangan.csv")
        if nama:
            try:
                tulis_csv(nama, self.daftar)
            except OSError as e:
                messagebox.showerror("Gagal menyimpan", f"{e}\n\nTutup berkasnya bila sedang dibuka di Excel.")


def tulis_csv(nama, daftar):
    """Rekap, lalu rincian tiap penampang beserta pasalnya."""
    with open(nama, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(KOLOM_REKAP)
        w.writerows(baris for baris, _ in daftar)
        for _, r in daftar:
            w.writerow([])
            w.writerow([r.judul])
            w.writerow(["Uraian", "Nilai", "Rumus / substitusi", "Pasal SNI 2847:2019"])
            w.writerows([b.uraian, b.nilai, b.rumus, b.pasal] for b in r.baris)
            w.writerows(["Catatan", c] for c in r.catatan)
            w.writerows(["Panduan", p] for p in r.panduan.splitlines() if p)


if __name__ == "__main__":
    Aplikasi().mainloop()
