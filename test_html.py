"""index.html harus memberi hasil yang sama persis dengan sni2847.py dan gambar.py.

Hitungan JavaScript dijalankan di Edge/Chrome tanpa jendela; dilewati bila browser tidak ada.
"""
import html
import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

import sni2847 as sni
from gambar import susun, susun_panjang

SUMBER = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")


def skrip(nama):
    return re.search(rf'<script id="{nama}">(.*?)</script>', SUMBER, re.S).group(1)


def cari_browser():
    for akar in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        for sub in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            p = Path(os.environ.get(akar, "-")) / sub
            if p.is_file():
                return str(p)
    return next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chrome", "msedge"))), None)


def kasus():
    """Masukan acak yang tetap, termasuk nilai yang salah dan penampang yang terlalu kecil."""
    a = random.Random(2847)
    p = a.choice
    for i in range(1500):
        umum = dict(fc=p([15, 20, 25, 28, 30, 35, 41.5, 55, 75]), fy=p([280, 420, 520, 600]),
                    selimut=p([20, 40, 50, 75]), db=p([10, 12.7, 13, 16, 19, 22, 25, 32]))
        rangka = dict(fyt=p([280, 420, 520]), ds=p([8, 10, 13]), dagg=p([10, 20, 40]), sistem=p([0, 1, 2]))
        b = p([0, 100, 150, 200, 250, 300, 375, 400, 500, 800, 1200])
        h = p([100, 250, 300, 400, 500, 555, 700, 950, 1500])
        if i % 3 == 0:
            yield "balok", dict(b=b, h=h, kaki=p([2, 3, 4, 6]), lapis=p([1, 1, 2, 3]), bf=p([0, 0, 450, 1000]),
                                ln=p([0, 100, 700, 2000, 6000, 7350]), **umum, **rangka)
        elif i % 3 == 1:
            yield "kolom", dict(b=b, h=h, kaki_b=p([2, 3, 4, 5]), kaki_h=p([2, 3, 4, 6]), hx=p([150, 200, 300, 400]),
                                nl=p([2, 8, 12]), pu=p([-1, 0, 0, 1000, 4000, 9000]), bulat=p([False, False, True]),
                                lu=p([0, 600, 2400, 3500, 4555]), **umum, **rangka)
        else:
            yield "pelat", dict(h=p([0, 60, 100, 120, 125, 150, 200, 250, 300, 600]), daerah=p([0, 1, 2, 3, 4]),
                                dua_arah=p([False, True]), tanpa_balok=p([False, True]),
                                bolak_balik=p([False, False, True]), **umum)


def hitung(jenis, arg):
    try:
        r = getattr(sni, "hitung_" + jenis)(**arg)
    except ValueError as e:
        return str(e)
    return {**asdict(r), "susun": [susun(r.gambar), susun(r.gambar, True)],
            "memanjang": [susun_panjang(r.gambar, w) for w in (340, 860)] if r.gambar.get("panjang") else []}


JALANKAN = """
document.title = "";
const FUNGSI = { balok: hitungBalok, kolom: hitungKolom, pelat: hitungPelat };
const hasil = KASUS.map(([jenis, arg]) => {
  try { const r = FUNGSI[jenis](arg); return { ...r, susun: [susun(r.gambar), susun(r.gambar, true)],
    memanjang: r.gambar.panjang ? [340, 860].map(w => susunPanjang(r.gambar, w)) : [] }; }
  catch (e) { return e instanceof RangeError ? e.message : "GALAT " + e.stack; }
});
document.getElementById("keluar").textContent = JSON.stringify(hasil);
"""


class Html(unittest.TestCase):
    maxDiff = 2000

    def sama(self, py, js, jejak):
        if isinstance(py, dict):
            self.assertIsInstance(js, dict, f"{jejak}: {js}")
            self.assertEqual(set(py), set(js), jejak)
            for k in py:
                self.sama(py[k], js[k], f"{jejak}.{k}")
        elif isinstance(py, (list, tuple)):
            self.assertEqual(len(py), len(js), f"{jejak}: {py} != {js}")
            for i, (x, y) in enumerate(zip(py, js)):
                self.sama(x, y, f"{jejak}[{i}]")
        elif isinstance(py, (int, float)) and not isinstance(py, bool):
            self.assertTrue(math.isclose(py, js, rel_tol=1e-9, abs_tol=1e-9), f"{jejak}: {py} != {js}")
        else:
            self.assertEqual(py, js, jejak)

    def test_data(self):
        """Teks pasal dan panduan di index.html sama dengan sni2847.py."""
        for nama in ("PASAL", "PANDUAN_LAPIS", "DAERAH", "SISTEM"):
            isi = json.loads(re.search(rf"^const {nama} = (.*);$", skrip("data"), re.M).group(1))
            self.assertEqual(isi, json.loads(json.dumps(getattr(sni, nama))), nama)

    def test_hitungan(self):
        browser = cari_browser()
        if not browser:
            self.skipTest("Edge/Chrome tidak ditemukan")
        daftar = list(kasus())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            hal = Path(t) / "uji.html"
            hal.write_text(f'<!DOCTYPE html><meta charset="utf-8"><pre id="keluar"></pre><script>{skrip("data")}'
                           f'{skrip("hitungan")}const KASUS = {json.dumps(daftar)};{JALANKAN}</script>', encoding="utf-8")
            keluar = subprocess.run([browser, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={t}/profil",
                                     "--dump-dom", hal.as_uri()], capture_output=True, timeout=120).stdout.decode("utf-8")
        isi = re.search(r'<pre id="keluar">(.+?)</pre>', keluar, re.S)
        self.assertIsNotNone(isi, "Skrip index.html gagal berjalan")
        js = json.loads(html.unescape(isi.group(1)))
        self.assertEqual(len(js), len(daftar))
        for (jenis, arg), j in zip(daftar, js):
            self.sama(hitung(jenis, arg), j, f"{jenis} {arg}")


if __name__ == "__main__":
    unittest.main()
