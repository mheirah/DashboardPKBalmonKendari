"""Penyimpanan data (SQLite), template Excel, dan pembuat nota dinas untuk aplikasi PK."""
import io
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

BASE = Path(__file__).parent
DB_PATH = BASE / "data" / "pk.db"
TAHUN = 2026
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]

KOP = ["KEMENTERIAN KOMUNIKASI DAN DIGITAL RI",
       "DIREKTORAT JENDERAL INFRASTRUKTUR DIGITAL",
       "BALAI MONITOR SPEKTRUM FREKUENSI RADIO DAN",
       "INFRASTRUKTUR DIGITAL KELAS II KENDARI"]
KOP_ALAMAT = ("Jl. D.I. Panjaitan Komp. BTN Kehutanan, Kendari, 93116, "
              "Telp. 081140202003, email: upt_kendari@postel.go.id")

NODIN_DEFAULT = {
    "nomor": "",
    "tanggal": "",
    "kepada": "Kepala Balai Monitor SFR ID Kelas II Kendari",
    "dari": "Ketua Subtim Tata Usaha Balai Monitor SFR ID Kelas II Kendari",
    "link": "https://s.komdigi.go.id/RekapCapaianPK_Kendari2026",
    "nama": "",
    "kop": True,
}


# ---------------------------------------------------------------- database
def conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS sasaran(kode TEXT PRIMARY KEY, nama TEXT);
    CREATE TABLE IF NOT EXISTS indikator(
        kode TEXT PRIMARY KEY, sasaran TEXT, nama TEXT, satuan TEXT,
        target_tahunan REAL, pagu REAL, pic TEXT, urut INTEGER);
    CREATE TABLE IF NOT EXISTS capaian(
        kode TEXT, tahun INTEGER, bulan INTEGER,
        target_bulan REAL, capaian_bulan REAL, capaian_sd REAL, persen REAL,
        realisasi REAL, keterangan TEXT, data_dukung TEXT, isu TEXT, mitigasi TEXT,
        updated_at TEXT, PRIMARY KEY(kode, tahun, bulan));
    CREATE TABLE IF NOT EXISTS kinerja_bulanan(tahun INTEGER, bulan INTEGER, persen REAL,
        PRIMARY KEY(tahun, bulan));
    CREATE TABLE IF NOT EXISTS pengaturan(kunci TEXT PRIMARY KEY, nilai TEXT);
    """)
    if c.execute("SELECT COUNT(*) FROM indikator").fetchone()[0] == 0:
        seed = json.loads((BASE / "seed.json").read_text(encoding="utf-8"))
        for k, v in seed["sasaran"].items():
            c.execute("INSERT INTO sasaran VALUES(?,?)", (k, v))
        for i, (kode, sas, nama, sat, tgt, pagu) in enumerate(seed["indikator"]):
            c.execute("INSERT INTO indikator VALUES(?,?,?,?,?,?,?,?)",
                      (kode, sas, nama, sat, tgt, pagu, "", i + 1))
        now = datetime.now().isoformat(timespec="seconds")
        for kode, bln, tb, cb, csd, p, rl, ket in seed["capaian"]:
            c.execute("INSERT INTO capaian VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (kode, TAHUN, bln, tb, cb, csd, p, rl, ket, "", "", "", now))
        for i, p in enumerate(seed["kinerja_bulanan"]):
            c.execute("INSERT INTO kinerja_bulanan VALUES(?,?,?)", (TAHUN, i + 1, p))
        c.commit()
    c.close()


def sasaran():
    with conn() as c:
        return {r["kode"]: r["nama"] for r in c.execute("SELECT * FROM sasaran ORDER BY kode")}


def indikator_df():
    with conn() as c:
        return pd.read_sql("SELECT * FROM indikator ORDER BY urut", c)


def get_indikator(kode):
    with conn() as c:
        r = c.execute("SELECT * FROM indikator WHERE kode=?", (kode,)).fetchone()
        return dict(r) if r else None


def save_indikator(kode, **f):
    with conn() as c:
        sets = ", ".join(f"{k}=?" for k in f)
        c.execute(f"UPDATE indikator SET {sets} WHERE kode=?", (*f.values(), kode))


def capaian_df(kode=None, tahun=TAHUN):
    q = "SELECT * FROM capaian WHERE tahun=?"
    a = [tahun]
    if kode:
        q += " AND kode=?"
        a.append(kode)
    with conn() as c:
        return pd.read_sql(q + " ORDER BY bulan", c, params=a)


def get_capaian(kode, bulan, tahun=TAHUN):
    with conn() as c:
        r = c.execute("SELECT * FROM capaian WHERE kode=? AND tahun=? AND bulan=?",
                      (kode, tahun, bulan)).fetchone()
        return dict(r) if r else None


def hitung_persen(capaian_sd, target_tahunan):
    if capaian_sd is None or not target_tahunan:
        return None
    return round(capaian_sd / target_tahunan * 100, 2)


def save_capaian(kode, bulan, tahun=TAHUN, **f):
    f["updated_at"] = datetime.now().isoformat(timespec="seconds")
    cols = ["target_bulan", "capaian_bulan", "capaian_sd", "persen", "realisasi",
            "keterangan", "data_dukung", "isu", "mitigasi", "updated_at"]
    old = get_capaian(kode, bulan, tahun) or {}
    vals = [f.get(k, old.get(k)) for k in cols]
    with conn() as c:
        c.execute(f"INSERT OR REPLACE INTO capaian(kode,tahun,bulan,{','.join(cols)}) "
                  f"VALUES(?,?,?,{','.join('?' * len(cols))})", (kode, tahun, bulan, *vals))


def delete_capaian(kode, bulan, tahun=TAHUN):
    with conn() as c:
        c.execute("DELETE FROM capaian WHERE kode=? AND tahun=? AND bulan=?", (kode, tahun, bulan))


def kinerja_bulanan(tahun=TAHUN):
    with conn() as c:
        return {r["bulan"]: r["persen"] for r in
                c.execute("SELECT * FROM kinerja_bulanan WHERE tahun=?", (tahun,))}


def save_kinerja_bulanan(bulan, persen, tahun=TAHUN):
    with conn() as c:
        if persen is None:
            c.execute("DELETE FROM kinerja_bulanan WHERE tahun=? AND bulan=?", (tahun, bulan))
        else:
            c.execute("INSERT OR REPLACE INTO kinerja_bulanan VALUES(?,?,?)", (tahun, bulan, persen))


def get_setting(key, default=None):
    with conn() as c:
        r = c.execute("SELECT nilai FROM pengaturan WHERE kunci=?", (key,)).fetchone()
        return json.loads(r["nilai"]) if r else default


def set_setting(key, value):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO pengaturan VALUES(?,?)", (key, json.dumps(value)))


def rekap_bulan(bulan, tahun=TAHUN):
    """Satu baris per indikator: data bulan itu (atau kosong bila belum diisi)."""
    ind = indikator_df()
    cap = capaian_df(tahun=tahun)
    cap = cap[cap.bulan == bulan].drop(columns=["tahun"])
    df = ind.merge(cap, on="kode", how="left")
    df["persen"] = [p if pd.notna(p) else hitung_persen(c if pd.notna(c) else None, t)
                    for p, c, t in zip(df.persen, df.capaian_sd, df.target_tahunan)]
    df["terisi"] = df.capaian_sd.notna()
    return df


def bulan_terisi(tahun=TAHUN):
    cap = capaian_df(tahun=tahun)
    return sorted(cap[cap.capaian_sd.notna()].bulan.unique().tolist())


# ---------------------------------------------------------------- format
def fnum(v, d=2):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    s = f"{v:,.{d}f}".rstrip("0").rstrip(".") if d else f"{v:,.0f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def frp(v):
    return "—" if v is None or pd.isna(v) else "Rp " + fnum(v, 0)


def fnodin(v, satuan):
    if v is None or pd.isna(v):
        return "-"
    s = f"{round(float(v), 2):g}"
    return s + ("%" if str(satuan).startswith("%") else "")


# ---------------------------------------------------------------- template Excel
TPL_COLS = ["No", "Kode", "Indikator kinerja", "Satuan", "Target tahunan", "Target bulan",
            "Capaian bulan", "Capaian s/d bulan", "% Capaian", "Pagu (Rp)",
            "Realisasi s/d bulan (Rp)", "Keterangan / data dukung"]


def template_xlsx(bulan=None, isi=False):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Input"
    thin = Side(style="thin", color="999999")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    kuning = PatternFill("solid", fgColor="FFF7D6")
    abu = PatternFill("solid", fgColor="E9ECEF")
    gelap = PatternFill("solid", fgColor="16191C")
    ws["A1"] = "TEMPLATE INPUT CAPAIAN PERJANJIAN KINERJA"
    ws["A1"].font = Font(bold=True, size=13)
    meta = [("Bulan", BULAN[bulan - 1] if bulan else ""), ("Tahun", TAHUN),
            ("Capaian kinerja bulanan (%) aplikasi Janji Kinerja",
             kinerja_bulanan().get(bulan) if (isi and bulan) else None)]
    for i, (k, v) in enumerate(meta):
        r = 3 + i
        ws.cell(r, 1, k).font = Font(bold=True)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
        c = ws.cell(r, 4, v)
        c.fill, c.border = kuning, bd
    dv = DataValidation(type="list", formula1='"' + ",".join(BULAN) + '"')
    ws.add_data_validation(dv)
    dv.add("D3")
    H = 7
    for j, h in enumerate(TPL_COLS, 1):
        c = ws.cell(H, j, h)
        c.font, c.fill, c.border = Font(bold=True, color="FFFFFF"), gelap, bd
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    df = rekap_bulan(bulan) if (isi and bulan) else indikator_df()
    for i, r in enumerate(df.to_dict("records")):
        R = H + 1 + i
        isian = ([r.get("target_bulan"), r.get("capaian_bulan"), r.get("capaian_sd"), r.get("persen"),
                  r["pagu"], r.get("realisasi"), r.get("keterangan")] if isi
                 else [None, None, None, None, r["pagu"], None, None])
        vals = [i + 1, r["kode"], r["nama"], r["satuan"], r["target_tahunan"]] + isian
        for j, v in enumerate(vals, 1):
            v = None if (isinstance(v, float) and pd.isna(v)) else v
            c = ws.cell(R, j, v)
            c.border = bd
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.fill = abu if j <= 5 or j == 10 else kuning
            if j in (10, 11):
                c.number_format = "#,##0"
    for j, w in enumerate([5, 7, 55, 8, 10, 10, 10, 11, 10, 16, 16, 60], 1):
        ws.column_dimensions[chr(64 + j)].width = w
    ws.freeze_panes = "F8"
    p = wb.create_sheet("Petunjuk")
    for i, t in enumerate([
        "Petunjuk pengisian",
        "1. Isi sel kuning saja. Sel abu-abu (kode, indikator, satuan, target tahunan, pagu) diubah lewat menu Pengaturan.",
        "2. Pilih Bulan di sel D3. Isi capaian kinerja bulanan (%) dari aplikasi Janji Kinerja di sel D5 bila ada.",
        "3. Angka tanpa tanda %. Desimal boleh pakai koma atau titik.",
        "4. % Capaian boleh dikosongkan: aplikasi menghitung Capaian s/d bulan ÷ Target tahunan × 100.",
        "5. Realisasi s/d bulan dalam rupiah penuh. Kosongkan bila indikator tidak punya anggaran.",
        "6. Unggah file ini di menu Input massal.",
    ], 1):
        p.cell(i, 1, t).font = Font(bold=(i == 1))
    p.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return None if pd.isna(v) else float(v)
    s = str(v).strip().replace("%", "").replace("Rp", "").replace(" ", "")
    if not s or s == "-":
        return None
    if s.count(".") > 1 or (s.count(".") == 1 and "," in s and s.index(".") < s.index(",")):
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def baca_template(file_bytes, nama_file):
    """Mengembalikan (bulan, kinerja, DataFrame baris, daftar pesan)."""
    if nama_file.lower().endswith(".csv"):
        raw = pd.read_csv(io.BytesIO(file_bytes), header=None, sep=None, engine="python", dtype=object)
    else:
        xl = pd.ExcelFile(io.BytesIO(file_bytes))
        sheet = "Input" if "Input" in xl.sheet_names else xl.sheet_names[0]
        raw = xl.parse(sheet, header=None, dtype=object)
    def bersih(v):
        if v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and not v.strip()):
            return None
        return v
    rows = [[bersih(v) for v in r] for r in raw.itertuples(index=False, name=None)]
    pesan, bulan, kinerja, hi = [], None, None, None
    for i, vals in enumerate(rows):
        lab = str(vals[0] or "").strip().lower()
        isi = next((v for v in vals[1:] if v not in (None, "")), None)
        if lab.startswith("bulan"):
            nm = str(isi or "").strip().lower()
            bulan = next((b + 1 for b, n in enumerate(BULAN) if n.lower() == nm), None)
        elif lab.startswith("capaian kinerja bulanan"):
            kinerja = _num(isi)
        if any(str(v or "").strip().lower() == "kode" for v in vals):
            hi = i
            break
    if hi is None:
        return None, None, None, ["Baris judul kolom tidak ditemukan. Gunakan template dari aplikasi."]
    if not bulan:
        pesan.append("Bulan di sel D3 kosong atau tidak dikenali.")
    head = [str(v or "").strip().lower() for v in rows[hi]]

    def col(*keys):
        for k in keys:
            for j, h in enumerate(head):
                if h == k or h.startswith(k):
                    return j
        return None
    C = {"kode": col("kode"), "target_bulan": col("target bulan"), "capaian_bulan": col("capaian bulan"),
         "capaian_sd": col("capaian s/d", "capaian sd"), "persen": col("% capaian"),
         "realisasi": col("realisasi"), "keterangan": col("keterangan")}
    if C["kode"] is None or C["capaian_sd"] is None:
        return None, None, None, ["Kolom Kode atau Capaian s/d bulan tidak ditemukan."]
    kode_ada = set(indikator_df().kode)
    out = []
    for v in rows[hi + 1:]:
        kode = str(v[C["kode"]] or "").strip()
        if not kode:
            continue
        if kode not in kode_ada:
            pesan.append(f"Kode {kode} tidak dikenal, dilewati.")
            continue
        rec = {"kode": kode}
        for k in ("target_bulan", "capaian_bulan", "capaian_sd", "persen", "realisasi"):
            rec[k] = _num(v[C[k]]) if C[k] is not None else None
        rec["keterangan"] = str(v[C["keterangan"]] or "").strip() if C["keterangan"] is not None else ""
        if rec["capaian_sd"] is None:
            pesan.append(f"{kode}: capaian s/d bulan kosong.")
        out.append(rec)
    return bulan, kinerja, pd.DataFrame(out), pesan


# ---------------------------------------------------------------- nota dinas (Word)
def _grid(table, widths):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tbl = table._tbl
    grid = tbl.tblGrid
    for gc in list(grid):
        grid.remove(gc)
    for w in widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(w.twips)))
        grid.append(gc)
    for row in table.rows:
        for c, w in zip(row.cells, widths):
            c.width = w
    tblPr = tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)


def nodin_docx(bulan, f):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    df = rekap_bulan(bulan)
    sas = sasaran()
    nb = BULAN[bulan - 1]
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
    sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2), Cm(2), Cm(2)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.paragraph_format.space_after = Pt(0)

    def para(text="", bold=False, size=None, align=None, underline=False, color=None,
             first=None, after=0, line=None):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.bold, r.underline = bold, underline
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        if align:
            p.alignment = align
        if first:
            p.paragraph_format.first_line_indent = Cm(first)
        p.paragraph_format.space_after = Pt(after)
        if line:
            p.paragraph_format.line_spacing = line
        return p

    kop_img = BASE / "assets" / "kop_surat.png"
    if f.get("kop") and kop_img.exists():
        # kop resmi (logo + teks + garis), selebar area tulis
        doc.add_picture(str(kop_img), width=sec.page_width - sec.left_margin - sec.right_margin)
        doc.paragraphs[-1].paragraph_format.space_after = Pt(10)
    elif f.get("kop"):
        for i, t in enumerate(KOP):
            para(t, bold=True, size=[14, 12, 10.5, 10.5][i], color="444444")
        p = para(KOP_ALAMAT, size=7, color="444444", after=8)
        pPr = p._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        b = OxmlElement("w:bottom")
        for k, v in (("w:val", "single"), ("w:sz", "12"), ("w:space", "1"), ("w:color", "555555")):
            b.set(qn(k), v)
        bdr.append(b)
        pPr.append(bdr)
    para("NOTA DINAS", bold=True, underline=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para("Nomor :" + (f.get("nomor") or "..."), align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
    meta = doc.add_table(rows=0, cols=2)
    meta.autofit = False
    for k, v in (("Kepada", f.get("kepada")), ("Dari", f.get("dari")),
                 ("Hal", f"Monitoring Capaian Kinerja Bulan {nb} {TAHUN}"),
                 ("Tanggal", f.get("tanggal") or "...")):
        cells = meta.add_row().cells
        cells[0].width, cells[1].width = Cm(3.5), Cm(13)
        cells[0].text, cells[1].text = k, ": " + (v or "")
    _grid(meta, [Cm(3.5), Cm(13.5)])
    para(after=6)
    para(f"Berdasarkan hasil monitoring capaian kinerja Tahun {TAHUN} yang telah di laksanakan oleh "
         f"masing-masing Tim Kerja dan Sub Bagian, bersama ini disampaikan Hasil Capaian Kinerja sampai "
         f"dengan Bulan {nb} Tahun {TAHUN}, sebagai berikut:",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, first=1.25, line=1.5, after=6)

    t = doc.add_table(rows=1, cols=4)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    widths = [Cm(4), Cm(7.6), Cm(2.3), Cm(2.6)]
    for i, h in enumerate(["SASARAN KEGIATAN", "INDIKATOR KINERJA SASARAN KEGIATAN", "TARGET", nb.upper()]):
        c = t.rows[0].cells[i]
        c.width = widths[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold, r.font.size = True, Pt(10)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    gi = 0
    for skode, g in df.groupby("sasaran", sort=False):
        gi += 1
        first = None
        for i, r in enumerate(g.to_dict("records")):
            cells = t.add_row().cells
            for j, w in enumerate(widths):
                cells[j].width = w
            nama = r["nama"]
            if nama.startswith("Persentase ") and not nama.startswith("Persentase (%)"):
                nama = "Persentase (%) " + nama[len("Persentase "):]
            for j, (txt, al) in enumerate([(f"{i + 1}. {nama}", WD_ALIGN_PARAGRAPH.LEFT),
                                           (fnodin(r["target_tahunan"], r["satuan"]), WD_ALIGN_PARAGRAPH.CENTER),
                                           (fnodin(r["capaian_sd"], r["satuan"]), WD_ALIGN_PARAGRAPH.CENTER)], 1):
                cells[j].text = ""
                run = cells[j].paragraphs[0].add_run(txt)
                run.font.size = Pt(10)
                cells[j].paragraphs[0].alignment = al
                cells[j].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if first is None:
                first = cells[0]
                run = first.paragraphs[0].add_run(f"{gi}. {sas.get(skode, skode)}")
                run.font.size = Pt(10)
            else:
                first = first.merge(cells[0])
        if first is not None:
            first.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            for p in first.paragraphs[1:]:
                p._p.getparent().remove(p._p)
    _grid(t, widths)
    for row in t.rows[1:]:
        trp = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trp.append(cs)
    para(after=6)
    para(f"Rekap Data Capaian Kinerja UPT Kendari Tahun {TAHUN} secara detail dapat dilihat di", line=1.5)
    para(f.get("link") or "", underline=True, color="1A56B0", after=6)
    para("Demikian disampaikan, atas perhatian dan arahan Bapak diucapkan terimakasih.", first=1.25, after=60)
    p = para(f.get("nama") or "(nama penanda tangan)")
    p.paragraph_format.left_indent = Cm(10)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def rekap_xlsx(bulan):
    df = rekap_bulan(bulan)
    out = df[["kode", "nama", "satuan", "target_tahunan", "target_bulan", "capaian_bulan", "capaian_sd",
              "persen", "pagu", "realisasi", "keterangan"]].rename(columns={
        "kode": "Kode", "nama": "Indikator", "satuan": "Satuan", "target_tahunan": "Target tahunan",
        "target_bulan": "Target bulan", "capaian_bulan": "Capaian bulan", "capaian_sd": "Capaian s/d bulan",
        "persen": "% Capaian", "pagu": "Pagu (Rp)", "realisasi": "Realisasi s/d (Rp)", "keterangan": "Keterangan"})
    buf = io.BytesIO()
    out.to_excel(buf, index=False, sheet_name=f"Rekap {BULAN[bulan - 1]}")
    return buf.getvalue()
