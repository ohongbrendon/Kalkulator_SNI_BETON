"""Uji hitungan terhadap angka hitung tangan.  Jalankan: python -m unittest"""
import unittest

from gambar import susun, susun_panjang
from sni2847 import PASAL, beta1, hitung_balok, hitung_kolom, hitung_pelat, letak_sengkang, rasio_susut


def nilai(r, uraian):
    return next(b.nilai for b in r.baris if b.uraian.startswith(uraian))


class Balok(unittest.TestCase):
    def test_srpmk(self):
        # d = 500-40-10-9,5 = 440,5
        r = hitung_balok(300, 500, 30, 420, sistem=2)
        self.assertAlmostEqual(r.as_min, 440.5, places=1)      # 1,4/420*300*440,5 menentukan
        # 0,85*30*0,835714*(3/7*440,5)*300/420 = 2873,7 < 0,025*300*440,5 = 3303,75
        self.assertAlmostEqual(r.as_max, 2873.7, delta=0.5)
        self.assertEqual((r.ringkas_min, r.ringkas_max), ("2D19", "10D19"))
        self.assertEqual(r.sengkang, "2D10-110/220")           # d/4 = 110,1; d/2 = 220,25

    def test_batas_0025_menentukan(self):
        r = hitung_balok(300, 500, 40, 420, sistem=2)
        self.assertAlmostEqual(r.as_max, 3303.75, places=2)
        self.assertGreater(hitung_balok(300, 500, 40, 420, sistem=0).as_max, 3303.75)

    def test_akar_fc_menentukan(self):
        r = hitung_balok(300, 500, 40, 420)
        self.assertAlmostEqual(r.as_min, 0.25 * 40 ** 0.5 / 420 * 300 * 440.5, places=3)

    def test_sayap_tarik(self):
        dasar = hitung_balok(300, 500, 30, 420).as_min
        self.assertAlmostEqual(hitung_balok(300, 500, 30, 420, bf=1000).as_min, 2 * dasar)
        self.assertAlmostEqual(hitung_balok(300, 500, 30, 420, bf=450).as_min, 1.5 * dasar)

    def test_dua_lapis(self):
        r = hitung_balok(300, 500, 30, 420, lapis=2)
        self.assertEqual(nilai(r, "Tinggi efektif"), "418,5 mm")

    def test_masukan_salah(self):
        for kw in ({"b": 0}, {"h": 50}, {"fc": -1}, {"lapis": 3}, {"bf": 100}):
            with self.assertRaises(ValueError):
                hitung_balok(**{"b": 300, "h": 500, "fc": 30, "fy": 420, **kw})


class Kolom(unittest.TestCase):
    def test_batas_rasio(self):
        for sistem, maks in ((0, 20000), (1, 20000), (2, 15000)):
            r = hitung_kolom(500, 500, sistem=sistem)
            self.assertAlmostEqual(r.as_min, 2500)
            self.assertAlmostEqual(r.as_max, maks)

    def test_pengekangan(self):
        # bc = 420; Ag/Ach-1 = 0,41723; (a) 0,3*0,41723*30/420 = 0,008941; (b) 0,006429
        r = hitung_kolom(500, 500, db=22, ds=13, kaki_b=4, kaki_h=4, hx=200)
        self.assertEqual(nilai(r, "Ash/(s·bc)"), "0,00894")
        # s = 4*132,73/(0,008941*420) = 141,4; dim/4 = 125; 6db = 132; so = 150
        self.assertEqual(r.sengkang, "D13-125/130")

    def test_aksial_tinggi(self):
        # Pu 4000 kN > 0,3*Ag*fc = 2250 kN; 0,2*1*12/10*4e6/(420*176400) = 0,012958
        r = hitung_kolom(500, 500, db=22, ds=13, kaki_b=4, kaki_h=4, hx=200, nl=12, pu=4000)
        self.assertEqual(nilai(r, "Ash/(s·bc)"), "0,01296")

    def test_hx(self):
        self.assertFalse(any("hx" in c for c in hitung_kolom(500, 500, hx=300).catatan))
        self.assertTrue(any("hx" in c for c in hitung_kolom(500, 500, hx=300, pu=4000).catatan))

    def test_persegi_panjang(self):
        # Kaki sejajar h dikalikan bc arah b (320), kaki sejajar b dikalikan 520
        r = hitung_kolom(400, 600)
        ras = 0.3 * (240000 / (320 * 520) - 1) * 30 / 420
        self.assertEqual(nilai(r, "Ash/s minimum (kaki ∥ h)"), f"{ras * 320:.3f} mm²/mm".replace(".", ","))
        self.assertEqual(nilai(r, "Ash/s minimum (kaki ∥ b)"), f"{ras * 520:.3f} mm²/mm".replace(".", ","))

    def test_bundar(self):
        r = hitung_kolom(500, bulat=True, db=25)
        self.assertAlmostEqual(r.as_min, 1963.5, places=1)
        self.assertEqual(r.ringkas_min, "6D25")                # 4 cukup luas, tetapi minimal 6


class Pelat(unittest.TestCase):
    def test_rasio(self):
        self.assertEqual(rasio_susut(280), 0.0020)
        self.assertAlmostEqual(rasio_susut(420), 0.0018)
        self.assertAlmostEqual(rasio_susut(550), 0.0014)

    def test_dua_arah(self):
        r = hitung_pelat(120, 30, 420)
        self.assertAlmostEqual(r.as_min, 216)
        # d = 120-20-5-10 = 85; 0,85*30*0,835714*(3/7*85)*1000/420 = 1848,4
        self.assertAlmostEqual(r.as_max, 1848.4, delta=0.5)
        self.assertEqual(r.ringkas_min, "D10-240")             # 2h menentukan

    def test_satu_arah(self):
        r = hitung_pelat(120, 30, 420, dua_arah=False)
        self.assertEqual(r.ringkas_min, "D10-300")             # kontrol retak menentukan
        self.assertEqual(nilai(r, "► Spasi tulangan susut"), "D10-360")


class Gambar(unittest.TestCase):
    def cek_jarak(self, r, maks, bersih):
        """Semua batang di dalam selimut dan tidak saling bertumpuk."""
        g, s = r.gambar, susun(r.gambar, maks)
        t = g["selimut"] + g["ds"] + g["db"] / 2 - 1e-6
        for i, (x, y) in enumerate(s["batang"]):
            self.assertTrue(t <= x <= g["b"] - t and t <= y <= g["h"] - t)
            for p, q in s["batang"][:i]:
                self.assertGreaterEqual(((x - p) ** 2 + (y - q) ** 2) ** 0.5, g["db"] + bersih - 1e-6)
        return s

    def test_balok(self):
        r = hitung_balok(300, 500, 30, 420)
        self.assertEqual(len(self.cek_jarak(r, False, 25)["batang"]), 2 + 2)
        s = self.cek_jarak(r, True, 25)
        self.assertEqual(len(s["batang"]), 2 + 10)
        self.assertIn("3 lapis", s["catatan"][0])

    def test_kolom(self):
        for kw in ({"h": 500}, {"h": 800}, {"bulat": True}):
            r = hitung_kolom(500, db=22, **kw)
            g = r.gambar
            self.assertEqual(len(self.cek_jarak(r, False, 40)["batang"]), g["nmin"])
            self.assertEqual(len(self.cek_jarak(r, True, 40)["batang"]), min(g["nmaks"], g["muat"]))

    def test_banyak_ukuran(self):
        for b in range(150, 1300, 50):
            for h in range(200, 1300, 150):
                for db in (13, 19, 32):
                    for maks in (False, True):
                        self.cek_jarak(hitung_balok(b, h, 30, 420, db=db, kaki=4), maks, 25)
                        self.cek_jarak(hitung_kolom(b + 100, h + 50, db=db, kaki_b=5), maks, 40)
                        self.cek_jarak(hitung_kolom(b + 100, db=db, bulat=True), maks, 40)

    def test_pelat(self):
        s = susun(hitung_pelat(120, 30, 420).gambar)
        self.assertAlmostEqual(s["batang"][1][0] - s["batang"][0][0], 240)


class Memanjang(unittest.TestCase):
    def test_balok(self):
        r = hitung_balok(300, 500, 30, 420, ln=6000)
        self.assertEqual(nilai(r, "► Daerah sengkang rapat"), "1.000 mm")
        # 50 + 9*110 = 1040 ≥ 1000 -> 10 per ujung; sisa 3920/220 = 17,8 -> 18 ruas, 17 di dalam
        self.assertEqual(nilai(r, "► Jumlah sengkang"), "37 buah")
        self.assertEqual(nilai(r, "Sambungan lewatan"), "s ≤ 100 mm")

    def test_kolom(self):
        def lo(b, h, lu):
            return nilai(hitung_kolom(b, h, lu=lu), "► Panjang daerah rapat")
        self.assertEqual(lo(400, 400, 2400), "450 mm")
        self.assertEqual(lo(400, 700, 3500), "700 mm")
        self.assertEqual(lo(400, 400, 3600), "600 mm")

    def test_ash(self):
        r = hitung_kolom(500, 500, db=22, ds=13, kaki_b=4, kaki_h=4, hx=200)
        # 0,3*(250000/176400-1)*30/420 * 125 * 420 = 469,4; 4D13 = 530,9
        self.assertEqual(nilai(r, "► Ash perlu / terpasang (kaki ∥ h)"), "469 / 531 mm²")

    def test_letak(self):
        """Spasi tidak pernah melebihi batas, simetris, dan zona ujung tertutup sengkang rapat."""
        for L in range(600, 9000, 370):
            for zona in (0, 450, 1000, 2400):
                for s1, s2 in ((80, 150), (110, 220), (150, 150)):
                    p = letak_sengkang(L, zona, s1, s2, 50)
                    x = p["x"]
                    self.assertAlmostEqual(x[0], 50)
                    self.assertAlmostEqual(x[-1], L - 50)
                    self.assertEqual(len(x), p["ujung"] if p["penuh"] else 2 * p["ujung"] + p["tengah"])
                    for a, b in zip(x, x[1:]):
                        rapat = a < zona - 1e-6 or b > L - zona + 1e-6
                        self.assertTrue(0 < b - a <= (s1 if rapat else s2) + 1e-6, (L, zona, s1, a, b))
                    for a, b in zip(x, reversed(x)):
                        self.assertAlmostEqual(a + b, L)

    def test_ujung_tidak_lebih_jarang(self):
        for b in range(300, 900, 50):
            for db in (16, 22, 32):
                for s in (0, 1, 2):
                    g = hitung_kolom(b, b, db=db, ds=13, sistem=s).gambar
                    self.assertLessEqual(g["s1"], g["s2"])

    def test_tanpa_panjang(self):
        self.assertIsNone(hitung_balok(300, 500, 30, 420).gambar["panjang"])
        with self.assertRaises(ValueError):
            hitung_balok(300, 500, 30, 420, ln=100)

    def test_gambar(self):
        for r in (hitung_balok(300, 500, 30, 420, ln=6000), hitung_kolom(500, 500, lu=3500)):
            s = susun_panjang(r.gambar, 340)
            self.assertEqual(sum(g[0] == "sengkang" for g in s["garis"]), len(r.gambar["panjang"]["x"]))
            for x, y, w, h in s["kotak"]:
                self.assertTrue(0 <= x and x + w <= 340 and 0 <= y and y + h <= s["tinggi"])


class LapisPelat(unittest.TestCase):
    def lapis(self, **kw):
        r = hitung_pelat(**{"h": 120, "fc": 30, "fy": 420, **kw})
        for p in r.pasal_dipakai():
            self.assertIn(p, PASAL)
        muka = {"atas" if y < r.gambar["h"] / 2 else "bawah" for _, y in susun(r.gambar)["batang"]}
        return r.lapis, muka

    def test_keputusan(self):
        dua = {"atas", "bawah"}
        self.assertEqual(self.lapis(), ("1 lapis BOLEH (BAWAH)", {"bawah"}))
        self.assertEqual(self.lapis(daerah=4), ("1 lapis BOLEH (ATAS)", {"atas"}))
        self.assertEqual(self.lapis(bolak_balik=True), ("2 lapis WAJIB", dua))
        self.assertEqual(self.lapis(daerah=1, dua_arah=False), ("2 lapis WAJIB", dua))
        self.assertEqual(self.lapis(daerah=1, tanpa_balok=True), ("2 lapis WAJIB", dua))
        self.assertEqual(self.lapis(daerah=1), ("2 lapis DISARANKAN", dua))
        self.assertEqual(self.lapis(daerah=2), ("2 lapis WAJIB", dua))
        self.assertEqual(self.lapis(daerah=3), ("2 lapis WAJIB", dua))
        self.assertEqual(self.lapis(h=250)[0], "1 lapis BOLEH (BAWAH)")
        self.assertEqual(self.lapis(h=300)[0], "2 lapis DISARANKAN")

    def test_sudut_satu_arah_ditolak(self):
        with self.assertRaises(ValueError):
            hitung_pelat(120, 30, 420, dua_arah=False, daerah=3)

    def test_tebal_kurang(self):
        # 2*20 + 4*10 + 25 = 105
        self.assertTrue(any("105" in c for c in hitung_pelat(100, 30, 420, daerah=3).catatan))
        self.assertFalse(any("Tebalkan" in c for c in hitung_pelat(105, 30, 420, daerah=3).catatan))


class Umum(unittest.TestCase):
    def test_beta1(self):
        for fc, b in ((20, .85), (28, .85), (35, .80), (55, .65), (70, .65)):
            self.assertAlmostEqual(beta1(fc), b)

    def test_semua_pasal_terdaftar(self):
        for s in (0, 1, 2):
            for r in (hitung_balok(300, 500, 30, 420, sistem=s, ln=6000), hitung_kolom(500, 500, sistem=s, lu=3500),
                      hitung_kolom(500, bulat=True, sistem=s),
                      hitung_pelat(120, 30, 420, dua_arah=bool(s))):
                for p in r.pasal_dipakai():
                    self.assertIn(p, PASAL)


if __name__ == "__main__":
    unittest.main()
