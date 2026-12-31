"""Ilustrasi penampang dan potongan memanjang.

susun() dan susun_panjang() menghitung posisi, lukis() dan lukis_panjang() menggambar ke Canvas.
"""
from math import cos, pi, sin

from sni2847 import f

BETON, GARIS, SENGKANG, BAJA, UKUR = "#e3e3df", "#555555", "#1f6fa8", "#b3261e", "#555555"


def _rata(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)] if n > 1 else [(a + b) / 2]


def _dalam(titik, kaki):
    """Posisi kaki sengkang dalam: dipilih merata dari batang di antara dua sudut."""
    isi, perlu = titik[1:-1], max(0, kaki - 2)
    if perlu >= len(isi):
        return isi
    return [isi[int((i + 0.5) * len(isi) / perlu)] for i in range(perlu)]


def _lapis(n, muat, kiri, kanan):
    """Bagi n batang ke lapisan; lapis berikutnya tepat segaris batang lapis pertama (25.2.2)."""
    x = _rata(kiri, kanan, min(n, muat))
    urut = [x[i // 2] if i % 2 == 0 else x[-1 - i // 2] for i in range(len(x))]   # dari tepi ke tengah
    hasil = []
    while n > 0:
        hasil.append(sorted(urut[:n]))
        n -= len(x)
    return hasil


def _sisi(n, bx, hy, nb_maks, nh_maks):
    """Jumlah batang di sisi b dan h, dengan jarak antar batang semirip mungkin."""
    calon = [(nb, n // 2 + 2 - nb) for nb in range(2, nb_maks + 1) if 2 <= n // 2 + 2 - nb <= nh_maks]
    return min(calon, key=lambda c: abs(bx / (c[0] - 1) - hy / (c[1] - 1)))


def susun(g, maks=False):
    """g = Hasil.gambar. Mengembalikan batang [(x, y)], ikat [(x1, y1, x2, y2)], label, catatan."""
    r = {"batang": [], "ikat": [], "label": [], "catatan": []}
    n, db, ds = g["nmaks" if maks else "nmin"], g["db"], g["ds"]
    b, h, tepi = g["b"], g["h"], g["selimut"] + ds + db / 2

    if g["jenis"] == "pelat":
        luar, dalam = g["selimut"] + db / 2, g["selimut"] + 1.5 * db
        t, t_lain = (dalam, luar) if g["dua_arah"] else (luar, dalam)
        for muka in ("atas", "bawah"):
            if muka not in g["tarik"] + g["lain"]:
                continue
            utama = muka in g["tarik"]
            s = g["s_maks" if maks and utama else "s_min"]
            jumlah = int((b - 1) // s) + 1
            awal = (b - (jumlah - 1) * s) / 2
            y, y_lain = (t, t_lain) if muka == "atas" else (h - t, h - t_lain)
            r["batang"] += [(awal + i * s, y) for i in range(jumlah)]
            r["ikat"].append((0, y_lain, b, y_lain))
            r["label"].append(f"{muka.capitalize()}: D{db:g}-{s:g} " + ("(muka tarik)" if utama else "(terusan / praktik)"))
        r["label"] += ["Garis: tulangan arah lain" if g["dua_arah"] else f"Garis: susut D{db:g}-{g['s_susut']:g}"]
        return r

    muat = g["muat"]
    if muat < (2 if g["jenis"] == "balok" else 4) or n < 2:
        r["catatan"].append("Tulangan tidak dapat disusun; lihat catatan hasil.")
        return r

    if g["jenis"] == "balok":
        jarak = db + 25
        atas = [(x, tepi + i * jarak) for i, l in enumerate(_lapis(g["natas"], muat, tepi, b - tepi)) for x in l]
        batas = max(y for _, y in atas) + jarak
        lapisan = _lapis(n, muat, tepi, b - tepi)
        bawah = [(x, h - tepi - i * jarak) for i, l in enumerate(lapisan) for x in l if h - tepi - i * jarak >= batas]
        r["batang"] = atas + bawah
        r["ikat"] = [(x, g["selimut"], x, h - g["selimut"])
                     for x in _dalam(_rata(tepi, b - tepi, min(n, muat)), g["kaki"])]
        r["label"] = [f"Atas {g['natas']}D{db:g}  |  Bawah (tarik) {n}D{db:g}"]
        if len(bawah) < n:
            r["catatan"].append(f"Hanya {len(bawah)} dari {n} batang yang muat.")
        elif len(lapisan) > g["lapis"]:
            r["catatan"].append(f"Perlu {len(lapisan)} lapis, hitungan memakai {g['lapis']} lapis: d lebih kecil.")
        if len(r["ikat"]) < g["kaki"] - 2:
            r["catatan"].append(f"{g['kaki']} kaki sengkang perlu ≥ {g['kaki']} batang selapis.")
    else:
        pasang = min(n, muat)
        if g["bulat"]:
            jari = b / 2 - tepi
            r["batang"] = [(b / 2 + jari * sin(2 * pi * i / pasang), h / 2 - jari * cos(2 * pi * i / pasang))
                           for i in range(pasang)]
        else:
            nb, nh = _sisi(pasang, b - 2 * tepi, h - 2 * tepi, g["nb"], g["nh"])
            xs, ys = _rata(tepi, b - tepi, nb), _rata(tepi, h - tepi, nh)
            r["batang"] = [(x, y) for x in xs for y in (ys[0], ys[-1])]
            r["batang"] += [(x, y) for y in ys[1:-1] for x in (xs[0], xs[-1])]
            tegak, datar = _dalam(xs, g["kaki_h"]), _dalam(ys, g["kaki_b"])
            c = g["selimut"]
            r["ikat"] = [(x, c, x, h - c) for x in tegak] + [(c, y, b - c, y) for y in datar]
            if len(tegak) < g["kaki_h"] - 2 or len(datar) < g["kaki_b"] - 2:
                r["catatan"].append("Batang per sisi kurang untuk jumlah kaki sengkang yang diisi.")
        r["label"] = [f"{pasang}D{db:g}"]
        if pasang < n:
            r["catatan"].append(f"Satu lapis hanya muat {pasang} dari {n} batang.")
    r["label"].append(f"Sengkang {g['sengkang']}")
    return r


def susun_panjang(g, lebar, tinggi=360):
    """Potongan memanjang (piksel), memakai tulangan minimum. Balok mendatar, kolom tegak.

    Arah memanjang berskala; tebal komponen dibatasi agar tetap terbaca.
    kotak (x, y, w, h); garis (jenis, x1, y1, x2, y2); ukur (x1, y1, x2, y2);
    teks (x, y, isi, rata) dengan y = tengah huruf.
    """
    p, balok = g["panjang"], g["jenis"] == "balok"
    r = {"tinggi": 0, "kotak": [], "garis": [], "ukur": [], "teks": [], "label": []}
    L, zona, c = p["panjang"], p["zona"], g["selimut"]
    tumpu = 26                                   # tebal gambar kolom / balok penumpu
    pj = (lebar if balok else tinggi) - 2 * tumpu - 16
    k = pj / L
    dim = g["h"] if balok else g["b"]
    tb = min(100, max(56, dim * k))
    kt = tb / dim
    awal = tumpu + 8                             # muka tumpuan, arah memanjang
    sisi = 42 if balok else (lebar - tb) / 2 - 20

    def garis(jenis, u1, v1, u2, v2):
        r["garis"].append((jenis, u1, v1, u2, v2) if balok else (jenis, v1, u1, v2, u2))

    def kotak(u, v, pu, pv):
        r["kotak"].append((u, v, pu, pv) if balok else (v, u, pv, pu))

    for u in (8, awal + pj):
        kotak(u, sisi - 16, tumpu, tb + 32)
    kotak(awal, sisi, pj, tb)
    for x in p["x"]:
        garis("sengkang", awal + x * k, sisi + c * kt, awal + x * k, sisi + tb - c * kt)
    batang = sorted(t[1 if balok else 0] for t in susun(g)["batang"])
    for i, v in enumerate(batang):
        if i == 0 or v - batang[i - 1] > 1:
            garis("baja", 8, sisi + v * kt, awal + pj + tumpu, sisi + v * kt)

    s = f"D{f(g['ds'])}-"
    ruas = [(0, L, g["s1"])]
    if zona and not p["penuh"]:
        ruas = [(0, zona, g["s1"]), (zona, L - zona, g["s2"]), (L - zona, L, g["s1"])]
    for i, (a, b, spasi) in enumerate(ruas):
        u1, u2, isi = awal + a * k, awal + b * k, s + str(spasi)
        sambung = g["sistem"] == 2 and i == 1
        if balok:
            y = sisi + tb + 30
            r["ukur"].append((u1, y, u2, y))
            r["teks"] += [((u1 + u2) / 2, y + 11, f(b - a), "tengah"), ((u1 + u2) / 2, y + 27, isi, "tengah")]
            if sambung:
                r["ukur"].append((u1, 26, u2, 26))
                r["teks"].append(((u1 + u2) / 2, 14, "Sambungan lewatan di sini", "tengah"))
        else:
            x = sisi + tb + 28
            r["ukur"].append((x, u1, x, u2))
            baris = [f(b - a), isi] + (["Sambungan", "di sini"] if sambung else [])
            for j, t in enumerate(baris):
                r["teks"].append((x + 8, (u1 + u2) / 2 + (j - (len(baris) - 1) / 2) * 16, t, "kiri"))
    if balok:
        y = sisi + tb + 72
        r["ukur"].append((awal, y, awal + pj, y))
        r["teks"].append((lebar / 2, y + 11, f"ℓn = {f(L)}", "tengah"))
        r["tinggi"] = y + 22
    else:
        x = sisi - 24
        r["ukur"].append((x, awal, x, awal + pj))
        r["teks"].append((x - 6, tinggi / 2, f"ℓu = {f(L)}", "kanan"))
        r["tinggi"] = tinggi

    D = f"D{g['db']:g}"
    if balok:
        r["label"].append(f"Atas {g['natas']}{D}, bawah {g['nmin']}{D}" + (" menerus" if g["sistem"] else ""))
    else:
        r["label"].append(f"Tulangan utama {g['nmin']}{D}")
    kaki = f"{g['kaki']}D{f(g['ds'])}" if balok else f"D{f(g['ds'])}"
    r["label"].append(f"Sengkang {kaki}: {len(p['x'])} buah")
    r["label"].append("Tebal komponen tidak berskala")
    return r


def lukis_panjang(cv, g):
    cv.delete("all")
    if not g:
        return
    lebar, tinggi = cv.winfo_width(), cv.winfo_height()
    kecil = ("Segoe UI", 9)
    if not g.get("panjang"):
        teks = "Pelat tidak memakai potongan memanjang." if g["jenis"] == "pelat" else "Isi ℓn atau ℓu untuk potongan memanjang."
        cv.create_text(lebar / 2, tinggi / 2, text=teks, width=lebar - 20, font=kecil)
        return
    s = susun_panjang(g, lebar, max(240, tinggi - 70))
    y0 = max(0, (tinggi - 60 - s["tinggi"]) / 2)
    for x, y, w, h in s["kotak"]:
        cv.create_rectangle(x, y0 + y, x + w, y0 + y + h, fill=BETON, outline=GARIS)
    for jenis, x1, y1, x2, y2 in s["garis"]:
        cv.create_line(x1, y0 + y1, x2, y0 + y2, fill=BAJA if jenis == "baja" else SENGKANG,
                       width=3 if jenis == "baja" else 1.5)
    for x1, y1, x2, y2 in s["ukur"]:
        cv.create_line(x1, y0 + y1, x2, y0 + y2, fill=UKUR, arrow="both", arrowshape=(6, 7, 3))
    for x, y, isi, rata in s["teks"]:
        cv.create_text(x, y0 + y, text=isi, font=kecil, anchor={"tengah": "center", "kiri": "w", "kanan": "e"}[rata])
    cv.create_text(lebar / 2, y0 + s["tinggi"] + 4, text="\n".join(s["label"]), font=kecil, anchor="n",
                   justify="center", width=lebar - 12)


def lukis(cv, g, maks=False):
    cv.delete("all")
    if not g:
        return
    lebar, tinggi = cv.winfo_width(), cv.winfo_height()
    s = susun(g, maks)
    b, h = g["b"], g["h"]
    skala = min((lebar - 80) / b, (tinggi - 130) / h)
    if skala <= 0:
        return
    x0, y0 = (lebar - b * skala) / 2 + 14, 38 + (tinggi - 130 - h * skala) / 2

    def X(x):
        return x0 + x * skala

    def Y(y):
        return y0 + y * skala

    bentuk = cv.create_oval if g.get("bulat") else cv.create_rectangle
    bentuk(X(0), Y(0), X(b), Y(h), fill=BETON, outline=GARIS, width=2)
    tebal = max(1.5, g["ds"] * skala)
    if g["jenis"] == "pelat":
        for x1, y1, x2, y2 in s["ikat"]:
            cv.create_line(X(x1), Y(y1), X(x2), Y(y2), fill=SENGKANG, width=max(2, g["db"] * skala))
    else:
        c = g["selimut"] + g["ds"] / 2
        bentuk(X(c), Y(c), X(b - c), Y(h - c), outline=SENGKANG, width=tebal)
        for x1, y1, x2, y2 in s["ikat"]:
            cv.create_line(X(x1), Y(y1), X(x2), Y(y2), fill=SENGKANG, width=tebal)
    jari = max(2.5, g["db"] * skala / 2)
    for x, y in s["batang"]:
        cv.create_oval(X(x) - jari, Y(y) - jari, X(x) + jari, Y(y) + jari, fill=BAJA, outline="")

    # Garis ukuran
    kecil = ("Segoe UI", 9)
    ya, xk = Y(0) - 12, X(0) - 12
    cv.create_line(X(0), ya, X(b), ya, arrow="both", fill=UKUR)
    teks_b = "1000 (per meter)" if g["jenis"] == "pelat" else ("Ø " if g.get("bulat") else "") + f"{b:g}"
    cv.create_text((X(0) + X(b)) / 2, ya - 9, text=teks_b, font=kecil)
    if not g.get("bulat"):
        cv.create_line(xk, Y(0), xk, Y(h), arrow="both", fill=UKUR)
        cv.create_text(xk - 10, (Y(0) + Y(h)) / 2, text=f"{h:g}", angle=90, font=kecil)
    y = Y(h) + 8
    for teks, warna in [(t, "#222222") for t in s["label"]] + [(t, BAJA) for t in s["catatan"]]:
        i = cv.create_text(lebar / 2, y, text=teks, fill=warna, anchor="n", width=lebar - 12,
                           justify="center", font=kecil)
        y = cv.bbox(i)[3] + 1
