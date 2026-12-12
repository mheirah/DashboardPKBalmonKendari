"""Aplikasi Dashboard Capaian Perjanjian Kinerja — Balai Monitor SFR Kendari.

Jalankan:  streamlit run app.py
"""
import os

import pandas as pd
import streamlit as st

import lib
from lib import BULAN, TAHUN, fnum, frp

ASET = lib.BASE / "assets"
st.set_page_config(page_title="Dashboard Capaian PK", page_icon=str(ASET / "logo_ikon.png"), layout="wide")
st.logo(str(ASET / "logo_balmon.png"), size="large", icon_image=str(ASET / "logo_ikon.png"))
lib.init_db()

# Warna dari logo KOMDIGI / Ditjen Infrastruktur Digital / Balmon Kendari
BIRU, BIRU_MUDA, KUNING, MERAH, ABU, ABU_MUDA = "#0A6BB0", "#0BA8E0", "#E8B71A", "#D7262D", "#545454", "#C9D6E2"
GELAP = BIRU  # dipakai grafik lama

# kategori status: (label, warna grafik, warna badge, ikon)
KAT = {
    "tercapai": ("Tercapai", BIRU, "blue", ":material/check_circle:"),
    "mendekati": ("Mendekati target", KUNING, "yellow", ":material/trending_up:"),
    "perhatian": ("Perlu perhatian", MERAH, "red", ":material/priority_high:"),
    "kosong": ("Belum diisi", ABU_MUDA, "gray", ":material/hourglass_empty:"),
}


# ------------------------------------------------------------------ kata sandi (opsional)
def cek_sandi():
    try:
        sandi = os.environ.get("PK_PASSWORD") or st.secrets.get("password")
    except Exception:
        sandi = os.environ.get("PK_PASSWORD")
    if not sandi or st.session_state.get("masuk"):
        return True
    st.image(str(ASET / "logo_gabungan.png"), width=430, alt="Logo Komdigi, Ditjen Infrastruktur Digital, dan Balmon Kendari")
    st.title("Dashboard Capaian PK")
    x = st.text_input("Kata sandi", type="password")
    if st.button("Masuk", type="primary"):
        if x == sandi:
            st.session_state.masuk = True
            st.rerun()
        st.error("Kata sandi salah.")
    return False


# ------------------------------------------------------------------ bantuan
def kategori(p):
    if p is None or pd.isna(p):
        return "kosong"
    if p >= 100:
        return "tercapai"
    return "mendekati" if p >= 90 else "perhatian"


def badge_status(p):
    label, _, warna, ikon = KAT[kategori(p)]
    st.badge(label, icon=ikon, color=warna)


def nama_pendek(nama):
    return pd.Series([nama]).str.replace(r"^(Persentase|Pelaksanaan|Pemenuhan)\s+", "", regex=True).iloc[0]


def bulan_aktif():
    return st.session_state.get("bulan") or (lib.bulan_terisi() or [1])[-1]


def pilih_bulan_sidebar():
    terisi = lib.bulan_terisi()
    default = st.session_state.get("bulan") or (terisi[-1] if terisi else 1)
    st.session_state.bulan = st.sidebar.selectbox(
        "Periode s.d. bulan", list(range(1, 13)), index=default - 1,
        format_func=lambda b: f"{BULAN[b - 1]} {TAHUN}" + ("" if b in terisi else " (kosong)"))
    st.sidebar.caption("Balai Monitor Spektrum Frekuensi Radio dan Infrastruktur Digital Kelas II Kendari")


def kepala():
    """Baris logo resmi di atas setiap halaman."""
    b = bulan_aktif()
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.image(str(ASET / "logo_gabungan.png"), width=430,
                 alt="Logo Komdigi, Ditjen Infrastruktur Digital, dan Balmon Kendari")
        st.badge(f"Periode s.d. {BULAN[b - 1]} {TAHUN}", icon=":material/calendar_month:", color="blue")


def banner(judul, isi, chips):
    """Kartu pembuka bergradasi biru seperti logo, berisi ringkasan dalam kalimat."""
    chip_html = "".join(
        f'<div style="background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.28);border-radius:14px;'
        f'padding:10px 16px;min-width:120px"><div style="font-size:26px;font-weight:800;line-height:1.1">{n}</div>'
        f'<div style="font-size:12.5px;opacity:.95;display:flex;align-items:center;gap:6px">'
        f'<span style="width:9px;height:9px;border-radius:3px;background:{w};display:inline-block"></span>{t}</div></div>'
        for n, t, w in chips)
    st.html(f"""
<div style="position:relative;overflow:hidden;border-radius:20px;padding:26px 30px;color:#fff;
            background:linear-gradient(115deg,#0A5A95 0%,#0A6BB0 45%,#0BA8E0 100%)">
  <div style="position:absolute;right:38px;top:-26px;width:120px;height:120px;border-radius:26px;background:rgba(255,255,255,.08)"></div>
  <div style="position:absolute;right:150px;bottom:-40px;width:90px;height:90px;border-radius:22px;background:rgba(255,255,255,.07)"></div>
  <div style="position:absolute;right:26px;bottom:22px;width:16px;height:16px;border-radius:4px;background:#E8B71A"></div>
  <div style="position:absolute;right:52px;top:22px;width:12px;height:12px;border-radius:3px;background:#8E1B1E"></div>
  <div style="font-size:12.5px;letter-spacing:.12em;text-transform:uppercase;opacity:.85;font-weight:600">{judul}</div>
  <div style="font-size:30px;font-weight:800;margin:6px 0 6px;line-height:1.2;max-width:900px">{isi[0]}</div>
  <div style="font-size:15px;opacity:.95;max-width:880px;line-height:1.5">{isi[1]}</div>
  <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:18px">{chip_html}</div>
</div>""")


# ------------------------------------------------------------------ halaman: beranda
def beranda():
    b = bulan_aktif()
    df = lib.rekap_bulan(b)
    df["kat"] = [kategori(p) if t else "kosong" for p, t in zip(df.persen, df.terisi)]
    n = df.kat.value_counts().to_dict()
    ok, dekat, perh, kosong = (n.get(k, 0) for k in ("tercapai", "mendekati", "perhatian", "kosong"))
    kbm = lib.kinerja_bulanan()
    kb = kbm.get(b)
    nka = df[df.kode == "2.1"].iloc[0] if (df.kode == "2.1").any() else None

    kepala()
    st.space("small")

    # ---- 1. ringkasan dalam kalimat
    if df.terisi.any():
        kalimat = [f"{ok} dari {len(df)} indikator sudah mencapai target",
                   " ".join(filter(None, [
                       f"Capaian kinerja bulan {BULAN[b - 1]} sebesar <b>{fnum(kb)}%</b>." if kb is not None else "",
                       f"{dekat} indikator hampir mencapai target (90–99%)." if dekat else "",
                       f"{perh} indikator masih di bawah 90% dan perlu perhatian." if perh else "",
                       f"{kosong} indikator belum dilaporkan." if kosong else "",
                       "Semua indikator sudah mencapai target. Pertahankan!" if ok == len(df) else ""]))]
    else:
        kalimat = [f"Belum ada data untuk {BULAN[b - 1]} {TAHUN}",
                   "Isi lewat menu tiap indikator atau menu Input massal."]
    banner(f"Capaian Perjanjian Kinerja {TAHUN} · s.d. {BULAN[b - 1]}", kalimat,
           [(ok, "Tercapai", "#FFFFFF"), (dekat, "Mendekati target", KUNING),
            (perh, "Perlu perhatian", MERAH), (kosong, "Belum diisi", ABU_MUDA)])
    st.space("small")

    # ---- 2. angka kunci
    seri = [kbm[i] for i in sorted(kbm) if i <= b]
    sebelum = kbm.get(b - 1)
    with st.grid(4, gap="medium", min_column_width=220):
        st.metric("Capaian kinerja bulan ini", "—" if kb is None else fnum(kb) + "%",
                  None if kb is None or sebelum is None else round(kb - sebelum, 2),
                  delta_description="poin dari bulan lalu", icon=":material/speed:", border=True, height="stretch",
                  chart_data=seri or None, chart_type="area",
                  help="Persentase capaian kinerja bulanan dari aplikasi Janji Kinerja (diubah di menu Pengaturan).")
        st.metric("Indikator tercapai", f"{ok} dari {len(df)}", icon=":material/task_alt:", border=True,
                  height="stretch", help="Indikator dengan persentase capaian tahunan ≥ 100%.")
        st.metric("Nilai Kinerja Anggaran", "—" if nka is None or pd.isna(nka.capaian_sd) else fnum(nka.capaian_sd),
                  None if nka is None else f"target {fnum(nka.target_tahunan)}", delta_color="off", delta_arrow="off",
                  icon=":material/account_balance:", border=True, height="stretch")
        if nka is not None and pd.notna(nka.realisasi) and nka.pagu:
            st.metric("Realisasi anggaran satker", fnum(nka.realisasi / nka.pagu * 100) + "%",
                      f"{frp(nka.realisasi)} dari {frp(nka.pagu)}", delta_color="off", delta_arrow="off",
                      icon=":material/payments:", border=True, height="stretch")
        else:
            st.metric("Realisasi anggaran satker", "—", icon=":material/payments:", border=True, height="stretch")

    # ---- 3. grafik ringkas
    kiri, kanan = st.columns([2, 3], gap="medium")
    with kiri.container(border=True, height="stretch"):
        st.markdown("**Sebaran status indikator**")
        st.caption("Berapa indikator yang sudah, hampir, dan belum mencapai target.")
        data = [{"name": KAT[k][0], "value": n.get(k, 0), "itemStyle": {"color": KAT[k][1]}}
                for k in KAT if n.get(k, 0)]
        st.echarts_chart({
            "title": {"text": f"{ok}/{len(df)}", "subtext": "tercapai", "left": "center", "top": "34%",
                      "textStyle": {"fontSize": 30, "fontWeight": 800, "color": BIRU},
                      "subtextStyle": {"fontSize": 13, "color": ABU}},
            "tooltip": {"trigger": "item", "formatter": "{b}: {c} indikator ({d}%)"},
            "legend": {"bottom": 0, "icon": "circle"},
            "series": [{"type": "pie", "radius": ["56%", "80%"], "center": ["50%", "45%"],
                        "itemStyle": {"borderRadius": 8, "borderColor": "#fff", "borderWidth": 3},
                        "label": {"show": False}, "data": data}],
        }, height=300, alt=f"Diagram donat: {ok} tercapai, {dekat} mendekati, {perh} perlu perhatian, {kosong} belum diisi")
    with kanan.container(border=True, height="stretch"):
        st.markdown("**Capaian kinerja per bulan**")
        st.caption("Garis putus-putus = target 100%. Titik kuning = bulan yang sedang dilihat.")
        ys = [kbm.get(i + 1) for i in range(12)]
        st.echarts_chart({
            "tooltip": {"trigger": "axis"},
            "grid": {"left": 40, "right": 20, "top": 30, "bottom": 30},
            "xAxis": {"type": "category", "data": [m[:3] for m in BULAN], "boundaryGap": False},
            "yAxis": {"type": "value", "min": 50, "max": 110, "interval": 10, "axisLabel": {"formatter": "{value}%"}},
            "series": [{
                "type": "line", "name": "Capaian kinerja", "smooth": True, "connectNulls": False,
                "symbolSize": 9, "lineStyle": {"width": 3, "color": BIRU}, "itemStyle": {"color": BIRU},
                "label": {"show": True, "position": "top", "formatter": "{c}%", "color": ABU, "fontSize": 11},
                "areaStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [
                    {"offset": 0, "color": "rgba(11,168,224,0.35)"}, {"offset": 1, "color": "rgba(11,168,224,0.02)"}]}},
                "data": [None if y is None else
                         ({"value": y, "itemStyle": {"color": KUNING, "borderColor": BIRU, "borderWidth": 2},
                           "symbolSize": 15} if i + 1 == b else y) for i, y in enumerate(ys)],
                "markLine": {"silent": True, "symbol": "none", "lineStyle": {"type": "dashed", "color": MERAH},
                             "label": {"formatter": "Target 100%", "color": MERAH}, "data": [{"yAxis": 100}]},
            }],
        }, height=300, alt="Grafik garis capaian kinerja per bulan")

    # ---- 4. rapor per indikator
    st.subheader("Rapor indikator", icon=":material/fact_check:")
    with st.container(horizontal=True, vertical_alignment="center"):
        pilihan = st.segmented_control(
            "Tampilkan", ["Semua"] + [KAT[k][0] for k in KAT], default="Semua", key="filter_rapor",
            label_visibility="collapsed")
        st.caption(":blue-badge[Tercapai] ≥ 100% · :yellow-badge[Mendekati] 90–99% · "
                   ":red-badge[Perlu perhatian] < 90% · :gray-badge[Belum diisi]")
    pilih_kat = next((k for k in KAT if KAT[k][0] == pilihan), None)
    sas = lib.sasaran()
    for skode, g in df.groupby("sasaran", sort=False):
        if pilih_kat:
            g = g[g.kat == pilih_kat]
        if g.empty:
            continue
        st.markdown(f"**{skode}** · :gray[{sas.get(skode, '')}]")
        with st.grid(4, gap="medium", min_column_width=240):
            for r in g.itertuples():
                with st.container(border=True, height="stretch"):
                    with st.container(horizontal=True, vertical_alignment="center",
                                      horizontal_alignment="distribute"):
                        st.markdown(f"**IKSK {r.kode}**")
                        badge_status(r.persen if r.terisi else None)
                    st.caption(nama_pendek(r.nama))
                    if r.terisi:
                        st.markdown(f"## {fnum(r.persen)}%")
                        st.progress(min(max(float(r.persen) / 100, 0.0), 1.0))
                        st.caption(f"Capaian {lib.fnodin(r.capaian_sd, r.satuan)} dari target "
                                   f"{lib.fnodin(r.target_tahunan, r.satuan)}")
                    else:
                        st.markdown("## —")
                        st.progress(0.0)
                        st.caption(f"Target {lib.fnodin(r.target_tahunan, r.satuan)}")
                    st.page_link(PAGES[r.kode], label="Lihat detail", icon=":material/arrow_forward:")

    # ---- 5. anggaran
    ang = df[df.pagu.notna() & (df.pagu > 0) & (df.kode != "2.1")].copy()
    if not ang.empty:
        ang["serapan"] = [(r / p * 100) if pd.notna(r) else 0 for r, p in zip(ang.realisasi, ang.pagu)]
        ang = ang.iloc[::-1]
        with st.container(border=True):
            st.markdown("**Serapan anggaran per kegiatan**")
            st.caption("Persentase realisasi anggaran dibanding pagu masing-masing indikator.")
            st.echarts_chart({
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 10, "right": 60, "top": 10, "bottom": 10, "containLabel": True},
                "xAxis": {"type": "value", "max": 100, "axisLabel": {"formatter": "{value}%"}},
                "yAxis": {"type": "category", "data": [f"IKSK {k}" for k in ang.kode]},
                "series": [{"type": "bar", "name": "Serapan", "barWidth": 18,
                            "showBackground": True, "backgroundStyle": {"color": "#EEF3F8", "borderRadius": 9},
                            "itemStyle": {"borderRadius": 9},
                            "label": {"show": True, "position": "right", "formatter": "{c}%"},
                            "data": [{"value": round(v, 1), "itemStyle": {"color": BIRU if v >= 75 else BIRU_MUDA}}
                                     for v in ang.serapan]}],
            }, height=46 * len(ang) + 30, alt="Grafik batang serapan anggaran per indikator")

    # ---- 6. tabel lengkap
    with st.expander("Tabel ringkasan lengkap", icon=":material/table_chart:"):
        tab = df[["kode", "nama", "kat", "target_tahunan", "capaian_sd", "persen", "realisasi", "pagu"]].copy()
        tab["kat"] = [KAT[k][0] for k in tab.kat]
        tab["serapan"] = [(r / p * 100) if (pd.notna(r) and p) else None for r, p in zip(tab.realisasi, tab.pagu)]
        st.dataframe(tab.drop(columns=["realisasi", "pagu"]), hide_index=True, width="stretch",
                     alt="Tabel ringkasan capaian semua indikator", column_config={
                         "kode": "Kode", "nama": st.column_config.TextColumn("Indikator", width="large"),
                         "kat": "Status", "target_tahunan": "Target", "capaian_sd": "Capaian s/d",
                         "persen": st.column_config.ProgressColumn("% Capaian", format="%.2f%%", min_value=0,
                                                                   max_value=130),
                         "serapan": st.column_config.ProgressColumn("Serapan anggaran", format="%.1f%%",
                                                                    min_value=0, max_value=100)})


# ------------------------------------------------------------------ halaman: per indikator
def halaman_indikator(kode):
    ind = lib.get_indikator(kode)
    b = bulan_aktif()
    sas = lib.sasaran()
    hist = lib.capaian_df(kode)
    cur = hist[hist.bulan == b]
    cur = cur.iloc[0] if not cur.empty else None
    persen = None if cur is None else (cur.persen if pd.notna(cur.persen) else lib.hitung_persen(cur.capaian_sd, ind["target_tahunan"]))

    kepala()
    st.caption(f"{ind['sasaran']} · {sas.get(ind['sasaran'], '')}")
    st.title(f"IKSK {kode}")
    st.markdown(f"#### {ind['nama']}")
    with st.container(horizontal=True, vertical_alignment="center"):
        badge_status(persen)
        if ind.get("pic"):
            st.markdown(f":material/person: PIC: **{ind['pic']}**")

    kat = kategori(persen)
    gauge_col, angka = st.columns([1, 2], gap="medium")
    with gauge_col.container(border=True, height="stretch"):
        st.markdown("**% capaian tahunan**")
        nilai = 0 if persen is None or pd.isna(persen) else round(float(persen), 2)
        st.echarts_chart({
            "series": [{
                "type": "gauge", "startAngle": 200, "endAngle": -20, "min": 0, "max": 130,
                "radius": "95%", "center": ["50%", "60%"],
                "progress": {"show": True, "width": 18, "roundCap": True, "itemStyle": {"color": KAT[kat][1]}},
                "axisLine": {"roundCap": True, "lineStyle": {"width": 18, "color": [[1, "#E6EFF7"]]}},
                "pointer": {"show": False}, "axisTick": {"show": False}, "splitLine": {"show": False},
                "axisLabel": {"show": False},
                "anchor": {"show": False},
                "detail": {"valueAnimation": True, "offsetCenter": [0, "0%"], "fontSize": 34, "fontWeight": 800,
                           "color": BIRU, "formatter": "{value}%" if persen is not None else "—"},
                "title": {"offsetCenter": [0, "32%"], "fontSize": 13, "color": ABU},
                "data": [{"value": nilai, "name": KAT[kat][0]}],
            }],
        }, height=220, alt=f"Gauge persentase capaian tahunan {fnum(persen)}%")
    with angka:
        with st.grid(2, gap="medium", min_column_width=200):
            st.metric("Target tahunan", f"{fnum(ind['target_tahunan'])} {ind['satuan']}", icon=":material/flag:",
                      border=True, height="stretch")
            st.metric(f"Capaian s/d {BULAN[b - 1]}", "—" if cur is None or pd.isna(cur.capaian_sd) else fnum(cur.capaian_sd),
                      icon=":material/insights:", border=True, height="stretch")
            if ind["pagu"]:
                rl = None if cur is None else cur.realisasi
                st.metric("Realisasi anggaran s/d", "—" if rl is None or pd.isna(rl) else fnum(rl / ind["pagu"] * 100) + "%",
                          f"{frp(rl)} dari {frp(ind['pagu'])}", delta_color="off", delta_arrow="off",
                          icon=":material/payments:", border=True, height="stretch")
            else:
                st.metric("Anggaran", "Tanpa pagu khusus", icon=":material/payments:", border=True, height="stretch")
            sisa = None if cur is None or pd.isna(cur.capaian_sd) else ind["target_tahunan"] - cur.capaian_sd
            st.metric("Selisih dari target", "—" if sisa is None else
                      ("Target terlampaui" if sisa <= 0 else f"kurang {fnum(sisa)}"),
                      icon=":material/straighten:", border=True, height="stretch")

    t1, t2, t3, t4 = st.tabs([":material/show_chart: Grafik", ":material/edit_note: Input laporan bulanan",
                              ":material/history: Riwayat", ":material/settings: Ubah indikator"])
    with t1:
        if hist.empty:
            st.info("Belum ada data. Isi di tab Input laporan bulanan.")
        else:
            x = [BULAN[i - 1][:3] for i in hist.bulan]
            bersih = lambda s: [None if pd.isna(v) else round(float(v), 2) for v in s]
            g1, g2 = st.columns(2, gap="medium")
            with g1.container(border=True):
                st.markdown("**Target dan capaian per bulan**")
                st.echarts_chart({
                    "tooltip": {"trigger": "axis"}, "legend": {"bottom": 0},
                    "grid": {"left": 10, "right": 10, "top": 20, "bottom": 40, "containLabel": True},
                    "xAxis": {"type": "category", "data": x}, "yAxis": {"type": "value"},
                    "series": [
                        {"type": "bar", "name": "Target bulan", "data": bersih(hist.target_bulan),
                         "itemStyle": {"color": ABU_MUDA, "borderRadius": [6, 6, 0, 0]}},
                        {"type": "bar", "name": "Capaian bulan", "data": bersih(hist.capaian_bulan),
                         "itemStyle": {"color": BIRU, "borderRadius": [6, 6, 0, 0]}}],
                }, height=320, alt="Grafik batang target dan capaian per bulan")
            with g2.container(border=True):
                st.markdown("**Capaian kumulatif terhadap target tahunan**")
                st.echarts_chart({
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": 10, "right": 20, "top": 30, "bottom": 20, "containLabel": True},
                    "xAxis": {"type": "category", "data": x, "boundaryGap": False}, "yAxis": {"type": "value"},
                    "series": [{
                        "type": "line", "name": "Capaian s/d bulan", "smooth": True, "symbolSize": 9,
                        "data": bersih(hist.capaian_sd), "lineStyle": {"width": 3, "color": BIRU_MUDA},
                        "itemStyle": {"color": BIRU}, "label": {"show": True, "position": "top"},
                        "areaStyle": {"color": "rgba(11,168,224,0.12)"},
                        "markLine": {"silent": True, "symbol": "none",
                                     "lineStyle": {"type": "dashed", "color": MERAH},
                                     "label": {"formatter": f"Target {fnum(ind['target_tahunan'])}", "color": MERAH,
                                               "position": "insideEndTop"},
                                     "data": [{"yAxis": float(ind["target_tahunan"] or 0)}]}}],
                }, height=320, alt="Grafik garis capaian kumulatif terhadap target tahunan")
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
            kirim = st.form_submit_button("Simpan laporan", icon=":material/save:", type="primary")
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
    kepala()
    st.title("Input massal dari template", icon=":material/upload_file:")
    st.caption("Untuk mengisi semua indikator sekaligus. Data bulan yang sama akan diperbarui.")
    b = bulan_aktif()
    c1, c2 = st.columns(2)
    c1.download_button(":material/download: Unduh template kosong", lib.template_xlsx(), "template_capaian_pk.xlsx", width="stretch")
    c2.download_button(f":material/download: Unduh template terisi ({BULAN[b - 1]})", lib.template_xlsx(b, isi=True),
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
    if st.button("Simpan semua", icon=":material/save:", type="primary", disabled=not bulan):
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
    kepala()
    st.title("Cetak nota dinas", icon=":material/print:")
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
        f["kop"] = st.checkbox("Sertakan kop surat resmi (dengan logo)", f["kop"])
        if st.form_submit_button("Simpan isian"):
            lib.set_setting("nodin", f)
            st.success("Isian tersimpan.")
    df = lib.rekap_bulan(b)
    if (~df.terisi).any():
        st.warning("Belum diisi untuk bulan ini: " + ", ".join(df[~df.terisi].kode))
    d1, d2 = st.columns(2)
    d1.download_button(":material/description: Unduh nodin (Word)", lib.nodin_docx(b, f), f"Nodin_Capaian_PK_{BULAN[b - 1]}_{TAHUN}.docx",
                       type="primary", width="stretch")
    d2.download_button(":material/table_view: Unduh rekap Excel", lib.rekap_xlsx(b), f"Rekap_Capaian_PK_{BULAN[b - 1]}_{TAHUN}.xlsx",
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
    kepala()
    st.title("Pengaturan", icon=":material/settings:")
    st.subheader("Capaian kinerja bulanan (aplikasi Janji Kinerja)")
    kb = lib.kinerja_bulanan()
    ed = st.data_editor(pd.DataFrame({"Bulan": BULAN, "Persen": [kb.get(i + 1) for i in range(12)]}),
                        hide_index=True, disabled=["Bulan"], width="stretch")
    if st.button("Simpan capaian bulanan", type="primary"):
        for i, p in enumerate(ed.Persen):
            lib.save_kinerja_bulanan(i + 1, None if pd.isna(p) else float(p))
        st.success("Tersimpan.")
    st.subheader("Cadangan data")
    st.download_button(":material/database: Unduh basis data (pk.db)", lib.DB_PATH.read_bytes(), "pk.db")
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

utama = [st.Page(beranda, title="Beranda", icon=":material/dashboard:", default=True),
         st.Page(input_massal, title="Input massal", icon=":material/upload_file:", url_path="input"),
         st.Page(cetak_nodin, title="Cetak nota dinas", icon=":material/print:", url_path="nodin"),
         st.Page(pengaturan, title="Pengaturan", icon=":material/settings:", url_path="pengaturan")]
nav = {"Menu utama": utama}
for skode in lib.sasaran():
    nav[f"Indikator {skode}"] = [PAGES[k] for k in ind_df[ind_df.sasaran == skode].kode]

pg = st.navigation(nav)
pilih_bulan_sidebar()
pg.run()
