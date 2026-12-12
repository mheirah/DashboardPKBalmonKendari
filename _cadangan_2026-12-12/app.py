"""Aplikasi Dashboard Capaian Perjanjian Kinerja — Balai Monitor SFR Kendari.

Jalankan:  streamlit run app.py
"""
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import lib
from lib import BULAN, TAHUN, fnum, frp

st.set_page_config(page_title="Dashboard Capaian PK", page_icon="📡", layout="wide")
lib.init_db()

MERAH, GELAP, ABU = "#C8371E", "#14171A", "#B8C0C7"
st.markdown("""
<style>
[data-testid="stSidebar"]{background:#14171A}
[data-testid="stSidebar"] *{color:#E9EDF0}
[data-testid="stSidebarNav"] a[aria-current="page"]{background:#C8371E;border-radius:6px}
[data-testid="stSidebarNav"] a[aria-current="page"] span{color:#fff !important}
[data-testid="stMetric"]{background:#fff;border:1px solid #D9DDE1;border-radius:10px;padding:14px 16px}
[data-testid="stMetricValue"]{font-weight:700}
.badge{display:inline-block;padding:3px 12px;border-radius:999px;font-size:13px;font-weight:600}
.ok{background:#14171A;color:#fff}.no{background:#C8371E;color:#fff}.na{background:#D9DDE1;color:#14171A}
.kop{font-size:13px;color:#4F5961}
</style>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ kata sandi (opsional)
def cek_sandi():
    try:
        sandi = os.environ.get("PK_PASSWORD") or st.secrets.get("password")
    except Exception:
        sandi = os.environ.get("PK_PASSWORD")
    if not sandi or st.session_state.get("masuk"):
        return True
    st.title("Dashboard Capaian PK")
    x = st.text_input("Kata sandi", type="password")
    if st.button("Masuk", type="primary"):
        if x == sandi:
            st.session_state.masuk = True
            st.rerun()
        st.error("Kata sandi salah.")
    return False


# ------------------------------------------------------------------ bantuan
def status(p):
    if p is None or pd.isna(p):
        return '<span class="badge na">Belum diisi</span>'
    return '<span class="badge ok">Tercapai</span>' if p >= 100 else '<span class="badge no">Belum tercapai</span>'


def bulan_aktif():
    return st.session_state.get("bulan") or (lib.bulan_terisi() or [1])[-1]


def pilih_bulan_sidebar():
    terisi = lib.bulan_terisi()
    default = st.session_state.get("bulan") or (terisi[-1] if terisi else 1)
    st.sidebar.markdown("### 📡 PK Monitor\nBalai Monitor SFR Kendari")
    st.session_state.bulan = st.sidebar.selectbox(
        "Periode s.d. bulan", list(range(1, 13)), index=default - 1,
        format_func=lambda b: f"{BULAN[b - 1]} {TAHUN}" + ("" if b in terisi else " (kosong)"))


def bar_persen(df):
    df = df.copy()
    df["label"] = df.kode + "  " + df.nama.str.replace(r"^(Persentase|Pelaksanaan|Pemenuhan)\s+", "", regex=True).str.slice(0, 48)
    df = df.iloc[::-1]
    warna = [GELAP if (p is not None and not pd.isna(p) and p >= 100) else MERAH for p in df.persen]
    fig = go.Figure(go.Bar(x=df.persen.fillna(0), y=df.label, orientation="h", marker_color=warna,
                           text=[("—" if pd.isna(p) else fnum(p) + "%") for p in df.persen], textposition="outside",
                           customdata=df.nama, hovertemplate="%{customdata}<br>%{x:.2f}%<extra></extra>"))
    fig.add_vline(x=100, line_dash="dash", line_color="#6B747C")
    fig.update_layout(height=34 * len(df) + 60, margin=dict(l=0, r=40, t=10, b=10),
                      xaxis=dict(range=[0, max(135, (df.persen.max() or 0) + 15)], title=None),
                      plot_bgcolor="#fff", paper_bgcolor="rgba(0,0,0,0)")
    return fig


# ------------------------------------------------------------------ halaman: beranda
def beranda():
    b = bulan_aktif()
    df = lib.rekap_bulan(b)
    isi = df[df.terisi]
    st.title("Capaian Perjanjian Kinerja 2026")
    st.caption(f"Balai Monitor Spektrum Frekuensi Radio Kendari · periode s.d. {BULAN[b - 1]} {TAHUN}")
    if isi.empty:
        st.info(f"Belum ada data untuk {BULAN[b - 1]}. Isi lewat menu tiap indikator atau Input massal.")
    ok = int((isi.persen >= 100).sum())
    nka = df[df.kode == "2.1"].iloc[0] if (df.kode == "2.1").any() else None
    kb = lib.kinerja_bulanan().get(b)
    c = st.columns(4)
    c[0].metric("Indikator tercapai", f"{ok} / {len(df)}", help="Persentase capaian tahunan ≥ 100%")
    c[1].metric("Capaian kinerja bulan ini", "—" if kb is None else fnum(kb) + "%",
                None if kb is None or b == 1 or lib.kinerja_bulanan().get(b - 1) is None
                else fnum(kb - lib.kinerja_bulanan()[b - 1]) + " poin dari bulan lalu")
    c[2].metric("Nilai Kinerja Anggaran", "—" if nka is None or pd.isna(nka.capaian_sd) else fnum(nka.capaian_sd),
                None if nka is None else f"target {fnum(nka.target_tahunan)}", delta_color="off")
    if nka is not None and pd.notna(nka.realisasi) and nka.pagu:
        c[3].metric("Realisasi anggaran satker", fnum(nka.realisasi / nka.pagu * 100) + "%",
                    f"{frp(nka.realisasi)} dari {frp(nka.pagu)}", delta_color="off")
    else:
        c[3].metric("Realisasi anggaran satker", "—")

    kiri, kanan = st.columns([3, 2])
    with kiri:
        st.subheader("Capaian kinerja per bulan")
        kbm = lib.kinerja_bulanan()
        ys = [kbm.get(i + 1) for i in range(12)]
        fig = go.Figure(go.Bar(x=[n[:3] for n in BULAN], y=[y or 0 for y in ys],
                               marker_color=[MERAH if i + 1 == b else ABU for i in range(12)],
                               text=[("" if y is None else fnum(y)) for y in ys], textposition="outside"))
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(range=[0, 115]),
                          plot_bgcolor="#fff", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")
        st.caption("Persentase capaian kinerja bulanan dari aplikasi Janji Kinerja (diubah di menu Pengaturan).")
    with kanan:
        st.subheader("Perlu perhatian")
        bel = isi[isi.persen < 100]
        kosong = df[~df.terisi]
        if bel.empty and kosong.empty:
            st.success("Semua indikator sudah mencapai target.")
        for r in bel.itertuples():
            st.page_link(PAGES[r.kode], label=f"**{r.kode}** · {fnum(r.persen)}% · {r.nama[:70]}", icon="🔴")
        for r in kosong.itertuples():
            st.page_link(PAGES[r.kode], label=f"**{r.kode}** · belum diisi · {r.nama[:60]}", icon="⚪")

    st.subheader("Persentase capaian tahunan per indikator")
    st.plotly_chart(bar_persen(df), width="stretch")
    st.subheader("Ringkasan")
    tab = df[["kode", "nama", "target_tahunan", "capaian_sd", "persen", "realisasi", "pagu"]].copy()
    tab["serapan"] = [(r / p * 100) if (pd.notna(r) and p) else None for r, p in zip(tab.realisasi, tab.pagu)]
    st.dataframe(tab.drop(columns=["realisasi", "pagu"]), hide_index=True, width="stretch", column_config={
        "kode": "Kode", "nama": st.column_config.TextColumn("Indikator", width="large"),
        "target_tahunan": "Target", "capaian_sd": "Capaian s/d",
        "persen": st.column_config.ProgressColumn("% Capaian", format="%.2f%%", min_value=0, max_value=130),
        "serapan": st.column_config.ProgressColumn("Serapan anggaran", format="%.1f%%", min_value=0, max_value=100)})


# ------------------------------------------------------------------ halaman: per indikator
def halaman_indikator(kode):
    ind = lib.get_indikator(kode)
    b = bulan_aktif()
    sas = lib.sasaran()
    hist = lib.capaian_df(kode)
    cur = hist[hist.bulan == b]
    cur = cur.iloc[0] if not cur.empty else None
    persen = None if cur is None else (cur.persen if pd.notna(cur.persen) else lib.hitung_persen(cur.capaian_sd, ind["target_tahunan"]))

    st.caption(f"{ind['sasaran']} · {sas.get(ind['sasaran'], '')}")
    st.title(f"IKSK {kode}")
    st.markdown(f"#### {ind['nama']}")
    st.markdown(status(persen) + (f"&nbsp; PIC: **{ind['pic']}**" if ind.get("pic") else ""), unsafe_allow_html=True)

    c = st.columns(4)
    c[0].metric("Target tahunan", f"{fnum(ind['target_tahunan'])} {ind['satuan']}")
    c[1].metric(f"Capaian s/d {BULAN[b - 1]}", "—" if cur is None or pd.isna(cur.capaian_sd) else fnum(cur.capaian_sd))
    c[2].metric("% Capaian tahunan", "—" if persen is None or pd.isna(persen) else fnum(persen) + "%")
    if ind["pagu"]:
        rl = None if cur is None else cur.realisasi
        c[3].metric("Realisasi anggaran s/d", "—" if rl is None or pd.isna(rl) else fnum(rl / ind["pagu"] * 100) + "%",
                    f"{frp(rl)} dari {frp(ind['pagu'])}", delta_color="off")
    else:
        c[3].metric("Anggaran", "Tanpa pagu khusus")

    t1, t2, t3, t4 = st.tabs(["📈 Grafik", "📝 Input laporan bulanan", "🗂️ Riwayat", "⚙️ Ubah indikator"])
    with t1:
        if hist.empty:
            st.info("Belum ada data. Isi di tab Input laporan bulanan.")
        else:
            x = [BULAN[i - 1][:3] for i in hist.bulan]
            g1, g2 = st.columns(2)
            f1 = go.Figure()
            f1.add_bar(x=x, y=hist.target_bulan, name="Target bulan", marker_color=ABU)
            f1.add_bar(x=x, y=hist.capaian_bulan, name="Capaian bulan", marker_color=GELAP)
            f1.update_layout(title="Target dan capaian per bulan", barmode="group", height=320,
                             margin=dict(l=0, r=0, t=40, b=0), plot_bgcolor="#fff", legend=dict(orientation="h"))
            g1.plotly_chart(f1, width="stretch")
            f2 = go.Figure()
            f2.add_scatter(x=x, y=hist.capaian_sd, mode="lines+markers+text", name="Capaian s/d bulan",
                           line=dict(color=MERAH, width=3), text=[fnum(v) for v in hist.capaian_sd], textposition="top center")
            f2.add_hline(y=ind["target_tahunan"], line_dash="dash", line_color="#6B747C",
                         annotation_text=f"Target tahunan {fnum(ind['target_tahunan'])}")
            f2.update_layout(title="Capaian kumulatif terhadap target tahunan", height=320,
                             margin=dict(l=0, r=0, t=40, b=0), plot_bgcolor="#fff", showlegend=False)
            g2.plotly_chart(f2, width="stretch")
        if cur is not None:
            st.markdown(f"**Keterangan capaian {BULAN[b - 1]}:** {cur.keterangan or '—'}")
            if cur.data_dukung:
                st.markdown(f"**Data dukung:** {cur.data_dukung}")
            if cur.isu:
                st.markdown(f"**Isu/risiko:** {cur.isu}")
            if cur.mitigasi:
                st.markdown(f"**Mitigasi:** {cur.mitigasi}")

    with t2:
        bl = st.selectbox("Bulan laporan", list(range(1, 13)), index=b - 1, key=f"bl_{kode}",
                          format_func=lambda m: f"{BULAN[m - 1]} {TAHUN}")
        ada = lib.get_capaian(kode, bl) or {}
        g = lambda k: None if ada.get(k) is None or pd.isna(ada.get(k)) else float(ada[k])
        with st.form(f"form_{kode}_{bl}"):
            a1, a2, a3 = st.columns(3)
            tb = a1.number_input("Target bulan", value=g("target_bulan"), format="%.2f")
            cb = a2.number_input("Capaian bulan", value=g("capaian_bulan"), format="%.2f")
            csd = a3.number_input("Capaian s/d bulan (kumulatif)", value=g("capaian_sd"), format="%.2f")
            a4, a5 = st.columns(2)
            ps = a4.number_input("% Capaian tahunan (kosongkan untuk dihitung otomatis)", value=g("persen"), format="%.2f")
            rl = a5.number_input("Realisasi anggaran s/d bulan (Rp)", value=g("realisasi"), format="%.0f",
                                 disabled=not ind["pagu"])
            ket = st.text_area("Keterangan capaian / laporan", value=ada.get("keterangan") or "", height=120)
            b1, b2, b3 = st.columns(3)
            dd = b1.text_input("Data dukung (link)", value=ada.get("data_dukung") or "")
            isu = b2.text_input("Isu / risiko", value=ada.get("isu") or "")
            mit = b3.text_input("Mitigasi", value=ada.get("mitigasi") or "")
            kirim = st.form_submit_button("💾 Simpan laporan", type="primary")
        if kirim:
            if csd is None:
                st.error("Capaian s/d bulan wajib diisi.")
            else:
                if ps is None or (ps == g("persen") and csd != g("capaian_sd")):
                    ps = lib.hitung_persen(csd, ind["target_tahunan"])
                lib.save_capaian(kode, bl, target_bulan=tb, capaian_bulan=cb, capaian_sd=csd, persen=ps,
                                 realisasi=rl if ind["pagu"] else None, keterangan=ket.strip(),
                                 data_dukung=dd.strip(), isu=isu.strip(), mitigasi=mit.strip())
                st.success(f"Laporan {BULAN[bl - 1]} tersimpan.")
                st.rerun()
        if ada:
            with st.expander("Hapus laporan bulan ini"):
                if st.checkbox(f"Saya yakin menghapus laporan {BULAN[bl - 1]}", key=f"yk_{kode}_{bl}") and \
                        st.button("Hapus", key=f"hp_{kode}_{bl}"):
                    lib.delete_capaian(kode, bl)
                    st.rerun()

    with t3:
        if hist.empty:
            st.info("Belum ada riwayat.")
        else:
            h = hist.copy()
            h["Bulan"] = [BULAN[i - 1] for i in h.bulan]
            h["persen"] = [p if pd.notna(p) else lib.hitung_persen(c, ind["target_tahunan"]) for p, c in zip(h.persen, h.capaian_sd)]
            st.dataframe(h[["Bulan", "target_bulan", "capaian_bulan", "capaian_sd", "persen", "realisasi", "keterangan", "updated_at"]],
                         hide_index=True, width="stretch", column_config={
                             "target_bulan": "Target bulan", "capaian_bulan": "Capaian bulan", "capaian_sd": "Capaian s/d",
                             "persen": st.column_config.NumberColumn("% Capaian", format="%.2f"),
                             "realisasi": st.column_config.NumberColumn("Realisasi (Rp)", format="%,.0f"),
                             "keterangan": st.column_config.TextColumn("Keterangan", width="large"),
                             "updated_at": "Diperbarui"})

    with t4:
        with st.form(f"ind_{kode}"):
            nama = st.text_area("Nama indikator", value=ind["nama"])
            d1, d2, d3, d4 = st.columns(4)
            sat = d1.text_input("Satuan", value=ind["satuan"])
            tgt = d2.number_input("Target tahunan", value=float(ind["target_tahunan"] or 0), format="%.2f")
            pagu = d3.number_input("Pagu (Rp)", value=float(ind["pagu"] or 0), format="%.0f")
            pic = d4.text_input("Penanggung jawab (PIC)", value=ind.get("pic") or "")
            if st.form_submit_button("Simpan perubahan", type="primary"):
                lib.save_indikator(kode, nama=nama.strip(), satuan=sat.strip(), target_tahunan=tgt,
                                   pagu=pagu or None, pic=pic.strip())
                st.success("Indikator diperbarui.")
                st.rerun()


# ------------------------------------------------------------------ halaman: input massal
def input_massal():
    st.title("Input massal dari template")
    st.caption("Untuk mengisi semua indikator sekaligus. Data bulan yang sama akan diperbarui.")
    b = bulan_aktif()
    c1, c2 = st.columns(2)
    c1.download_button("⬇️ Unduh template kosong", lib.template_xlsx(), "template_capaian_pk.xlsx", width="stretch")
    c2.download_button(f"⬇️ Unduh template terisi ({BULAN[b - 1]})", lib.template_xlsx(b, isi=True),
                       f"capaian_pk_{BULAN[b - 1].lower()}_{TAHUN}.xlsx", width="stretch")
    up = st.file_uploader("Unggah template yang sudah diisi (.xlsx atau .csv)", type=["xlsx", "csv"])
    if not up:
        return
    bulan, kinerja, df, pesan = lib.baca_template(up.getvalue(), up.name)
    for p in pesan:
        st.warning(p)
    if df is None or df.empty:
        return
    st.markdown(f"**{BULAN[bulan - 1] if bulan else '?'} {TAHUN}** · {len(df)} indikator · "
                f"capaian kinerja bulanan {'tidak diisi' if kinerja is None else fnum(kinerja) + '%'}")
    st.dataframe(df, hide_index=True, width="stretch")
    if st.button("💾 Simpan semua", type="primary", disabled=not bulan):
        ind = lib.indikator_df().set_index("kode")
        for r in df.to_dict("records"):
            r = {k: (None if (isinstance(v, float) and pd.isna(v)) else v) for k, v in r.items()}
            if r["capaian_sd"] is None:
                continue
            t = ind.loc[r["kode"], "target_tahunan"]
            lib.save_capaian(r["kode"], bulan, target_bulan=r["target_bulan"], capaian_bulan=r["capaian_bulan"],
                             capaian_sd=r["capaian_sd"], persen=r["persen"] if r["persen"] is not None else lib.hitung_persen(r["capaian_sd"], t),
                             realisasi=r["realisasi"], keterangan=r["keterangan"])
        if kinerja is not None:
            lib.save_kinerja_bulanan(bulan, kinerja)
        st.session_state.bulan = bulan
        st.success(f"Data {BULAN[bulan - 1]} tersimpan.")


# ------------------------------------------------------------------ halaman: nota dinas
def cetak_nodin():
    st.title("Cetak nota dinas")
    st.caption("Format nodin Monitoring Capaian Kinerja bulanan. Tabel dan Hal terisi otomatis dari data bulan terpilih.")
    b = bulan_aktif()
    f = {**lib.NODIN_DEFAULT, **(lib.get_setting("nodin", {}) or {})}
    with st.form("nodin"):
        c1, c2 = st.columns(2)
        f["nomor"] = c1.text_input("Nomor", f["nomor"], placeholder="…/Lokmon.74/PR.04.07/…/2026")
        f["tanggal"] = c2.text_input("Tanggal", f["tanggal"], placeholder="04 Desember 2026")
        f["kepada"] = c1.text_input("Kepada", f["kepada"])
        f["dari"] = c2.text_input("Dari", f["dari"])
        f["link"] = c1.text_input("Link rekap detail", f["link"])
        f["nama"] = c2.text_input("Nama penanda tangan", f["nama"])
        f["kop"] = st.checkbox("Sertakan kop surat (teks, tanpa logo)", f["kop"])
        if st.form_submit_button("Simpan isian"):
            lib.set_setting("nodin", f)
            st.success("Isian tersimpan.")
    df = lib.rekap_bulan(b)
    if (~df.terisi).any():
        st.warning("Belum diisi untuk bulan ini: " + ", ".join(df[~df.terisi].kode))
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Unduh nodin (Word)", lib.nodin_docx(b, f), f"Nodin_Capaian_PK_{BULAN[b - 1]}_{TAHUN}.docx",
                       type="primary", width="stretch")
    d2.download_button("⬇️ Unduh rekap Excel", lib.rekap_xlsx(b), f"Rekap_Capaian_PK_{BULAN[b - 1]}_{TAHUN}.xlsx",
                       width="stretch")
    st.markdown("#### Pratinjau tabel")
    sas = lib.sasaran()
    rows = []
    for skode, g in df.groupby("sasaran", sort=False):
        for i, r in enumerate(g.to_dict("records")):
            rows.append({"Sasaran kegiatan": sas.get(skode, skode) if i == 0 else "",
                         "Indikator kinerja sasaran kegiatan": f"{i + 1}. {r['nama']}",
                         "Target": lib.fnodin(r["target_tahunan"], r["satuan"]),
                         BULAN[b - 1].upper(): lib.fnodin(r["capaian_sd"], r["satuan"])})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# ------------------------------------------------------------------ halaman: pengaturan
def pengaturan():
    st.title("Pengaturan")
    st.subheader("Capaian kinerja bulanan (aplikasi Janji Kinerja)")
    kb = lib.kinerja_bulanan()
    ed = st.data_editor(pd.DataFrame({"Bulan": BULAN, "Persen": [kb.get(i + 1) for i in range(12)]}),
                        hide_index=True, disabled=["Bulan"], width="stretch")
    if st.button("Simpan capaian bulanan", type="primary"):
        for i, p in enumerate(ed.Persen):
            lib.save_kinerja_bulanan(i + 1, None if pd.isna(p) else float(p))
        st.success("Tersimpan.")
    st.subheader("Cadangan data")
    st.download_button("⬇️ Unduh basis data (pk.db)", lib.DB_PATH.read_bytes(), "pk.db")
    st.caption("Simpan file ini secara berkala. Untuk memulihkan, ganti file data/pk.db dengan cadangan.")


# ------------------------------------------------------------------ navigasi
if not cek_sandi():
    st.stop()

ind_df = lib.indikator_df()
PAGES = {}


def _buat(kode):
    def _p():
        halaman_indikator(kode)
    _p.__name__ = "iksk_" + kode.replace(".", "_")
    return _p


for r in ind_df.itertuples():
    pendek = r.nama.replace("Persentase ", "").replace("Pelaksanaan ", "")[:38]
    PAGES[r.kode] = st.Page(_buat(r.kode), title=f"{r.kode} {pendek}", url_path="iksk-" + r.kode.replace(".", "-"))

utama = [st.Page(beranda, title="Beranda", icon="🏠", default=True),
         st.Page(input_massal, title="Input massal", icon="📥", url_path="input"),
         st.Page(cetak_nodin, title="Cetak nota dinas", icon="🖨️", url_path="nodin"),
         st.Page(pengaturan, title="Pengaturan", icon="⚙️", url_path="pengaturan")]
nav = {"Menu utama": utama}
for skode in lib.sasaran():
    nav[f"Indikator {skode}"] = [PAGES[k] for k in ind_df[ind_df.sasaran == skode].kode]

pg = st.navigation(nav)
pilih_bulan_sidebar()
pg.run()
