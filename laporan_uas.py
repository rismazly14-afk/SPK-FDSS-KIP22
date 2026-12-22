"""
laporan_uas.py
==============================================================================
Pembangun Laporan Evaluasi & Rekomendasi UAS (PDF + Markdown) untuk SPK KIP-Kuliah.

Semua angka, tabel, dan grafik dihitung LANGSUNG dari hasil yang dibuat notebook
(ctx), sehingga laporan selalu konsisten dengan data simulasi, kode, dan web.
Satu model konten (blok) dirender ke dua format: PDF (reportlab) dan Markdown.
==============================================================================
"""
from __future__ import annotations

import copy
import datetime
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import fdss_engine as E

NAVY, BLUE, AMBER, GREEN, RED, GREY, VIOLET = "#0B2545", "#1E3E62", "#F59E0B", "#059669", "#DC2626", "#64748B", "#7C3AED"
KAT_WARNA = {"SANGAT LAYAK": GREEN, "LAYAK": "#2563EB", "DIPERTIMBANGKAN": "#D97706", "KURANG LAYAK": RED,
             "TIDAK MEMENUHI SYARAT": "#94A3B8"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": .25, "figure.dpi": 130})


# ======================================================================================
# MODEL KONTEN
# ======================================================================================
class Dok:
    def __init__(self):
        self.b = []

    def h1(self, t): self.b.append(("h1", t))
    def h2(self, t): self.b.append(("h2", t))
    def h3(self, t): self.b.append(("h3", t))
    def p(self, t): self.b.append(("p", t))
    def ul(self, items): self.b.append(("ul", list(items)))
    def kotak(self, t): self.b.append(("box", t))
    def pb(self): self.b.append(("pb",))
    def gambar(self, path, judul, lebar=16.0): self.b.append(("im", path, judul, lebar))
    def tabel(self, df, judul=None, lebar=None, kecil=False): self.b.append(("tb", df, judul, lebar, kecil))


def _fmt(v):
    if isinstance(v, (float, np.floating)):
        if np.isnan(v): return "-"
        return f"{v:,.4f}".rstrip("0").rstrip(".") if abs(v) < 10 else f"{v:,.2f}".rstrip("0").rstrip(".")
    if isinstance(v, (int, np.integer)): return f"{int(v):,}".replace(",", ".") if abs(v) >= 10000 else str(int(v))
    if v is None or (isinstance(v, float) and np.isnan(v)): return "-"
    try:
        if pd.isna(v): return "-"
    except (TypeError, ValueError):
        pass
    return str(v)


def _rows(df):
    return [[_fmt(c) for c in df.columns]] + [[_fmt(v) for v in r] for r in df.itertuples(index=False)]


# ======================================================================================
# RENDER MARKDOWN
# ======================================================================================
def render_md(dok: Dok, judul: str, meta: str) -> str:
    out = [f"# {judul}", meta, ""]
    for blok in dok.b:
        k = blok[0]
        if k == "h1": out += ["", f"## {blok[1]}", ""]
        elif k == "h2": out += ["", f"### {blok[1]}", ""]
        elif k == "h3": out += ["", f"#### {blok[1]}", ""]
        elif k == "p": out += [blok[1], ""]
        elif k == "ul": out += [f"- {x}" for x in blok[1]] + [""]
        elif k == "box": out += [f"> {blok[1]}", ""]
        elif k == "im": out += [f"![{blok[2]}]({blok[1].replace(os.sep, '/')})", f"*{blok[2]}*", ""]
        elif k == "tb":
            rows = _rows(blok[1])
            if blok[2]: out += [f"**{blok[2]}**", ""]
            out.append("| " + " | ".join(c.replace("|", "/") for c in rows[0]) + " |")
            out.append("|" + "|".join(["---"] * len(rows[0])) + "|")
            out += ["| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in rows[1:]]
            out.append("")
    return "\n".join(out)


# ======================================================================================
# RENDER PDF
# ======================================================================================
def _daftar_font():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    d = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    for nama, f in [("DJ", "DejaVuSans.ttf"), ("DJ-B", "DejaVuSans-Bold.ttf"), ("DJ-I", "DejaVuSans-Oblique.ttf"),
                    ("DJ-BI", "DejaVuSans-BoldOblique.ttf"), ("DJ-M", "DejaVuSansMono.ttf")]:
        pdfmetrics.registerFont(TTFont(nama, os.path.join(d, f)))
    pdfmetrics.registerFontFamily("DJ", normal="DJ", bold="DJ-B", italic="DJ-I", boldItalic="DJ-BI")


def _inline(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"`([^`]+)`", r"<font name='DJ-M' size='8'>\1</font>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def render_pdf(dok: Dok, path: str, judul: str, ident: dict, footer: str):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle, ListFlowable, ListItem)
    _daftar_font()
    navy, amber = colors.HexColor(NAVY), colors.HexColor(AMBER)
    S = {
        "title": ParagraphStyle("t", fontName="DJ-B", fontSize=22, leading=27, textColor=navy, alignment=TA_CENTER),
        "sub": ParagraphStyle("s", fontName="DJ", fontSize=11, leading=15, textColor=colors.HexColor(GREY), alignment=TA_CENTER),
        "h1": ParagraphStyle("h1", fontName="DJ-B", fontSize=14, leading=18, textColor=colors.white, backColor=navy,
                             borderPadding=(5, 6, 5, 6), spaceBefore=12, spaceAfter=10),
        "h2": ParagraphStyle("h2", fontName="DJ-B", fontSize=11.5, leading=15, textColor=navy, spaceBefore=10, spaceAfter=4),
        "h3": ParagraphStyle("h3", fontName="DJ-B", fontSize=10, leading=13, textColor=colors.HexColor(BLUE), spaceBefore=6, spaceAfter=2),
        "p": ParagraphStyle("p", fontName="DJ", fontSize=9, leading=13, alignment=TA_JUSTIFY, spaceAfter=5),
        "cap": ParagraphStyle("c", fontName="DJ-I", fontSize=8, leading=10, textColor=colors.HexColor(GREY), alignment=TA_CENTER, spaceAfter=8),
        "cell": ParagraphStyle("cell", fontName="DJ", fontSize=7.5, leading=9.2),
        "cellk": ParagraphStyle("cellk", fontName="DJ", fontSize=6.6, leading=8.2),
        "head": ParagraphStyle("hd", fontName="DJ-B", fontSize=7.5, leading=9.2, textColor=colors.white),
        "headk": ParagraphStyle("hdk", fontName="DJ-B", fontSize=6.6, leading=8.2, textColor=colors.white),
        "box": ParagraphStyle("b", fontName="DJ", fontSize=8.6, leading=12, backColor=colors.HexColor("#FEF3C7"),
                              borderColor=amber, borderWidth=.8, borderPadding=6, spaceBefore=4, spaceAfter=9),
        "tcap": ParagraphStyle("tc", fontName="DJ-B", fontSize=8.5, leading=11, textColor=navy, spaceAfter=3),
    }
    lebar_hal = A4[0] - 4 * cm
    el = [Spacer(1, 4.5 * cm), Paragraph(_inline(judul), S["title"]), Spacer(1, .4 * cm),
          Paragraph("Final Capstone Evaluation &amp; Code Review • Sistem Pendukung Keputusan (MPP215205)", S["sub"]),
          Paragraph("Program Studi S1 Sistem Informasi • Universitas Lembah Dempo", S["sub"]), Spacer(1, 1.2 * cm)]
    idt = Table([[Paragraph(f"<b>{_inline(k)}</b>", S["cell"]), Paragraph(_inline(str(v)), S["cell"])] for k, v in ident.items()],
                colWidths=[4.2 * cm, lebar_hal - 4.2 * cm - 2 * cm], hAlign="CENTER")
    idt.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    el += [idt, PageBreak()]
    for blok in dok.b:
        k = blok[0]
        if k in ("h1", "h2", "h3"):
            el.append(Paragraph(_inline(blok[1]), S[k]))
        elif k == "p":
            el.append(Paragraph(_inline(blok[1]), S["p"]))
        elif k == "box":
            el.append(Paragraph(_inline(blok[1]), S["box"]))
        elif k == "pb":
            el.append(PageBreak())
        elif k == "ul":
            el.append(ListFlowable([ListItem(Paragraph(_inline(x), S["p"]), leftIndent=12) for x in blok[1]],
                                   bulletType="bullet", start="•", leftIndent=12, bulletFontSize=8))
        elif k == "im":
            from PIL import Image as PI
            w, h = PI.open(blok[1]).size
            lw = min(blok[3] * cm, lebar_hal)
            el.append(KeepTogether([Image(blok[1], width=lw, height=lw * h / w, hAlign="CENTER"), Paragraph(_inline(blok[2]), S["cap"])]))
        elif k == "tb":
            _, df, jd, lebar, kecil = blok
            rows = _rows(df)
            sc, sh = (S["cellk"], S["headk"]) if kecil else (S["cell"], S["head"])
            data = [[Paragraph(_inline(c), sh) for c in rows[0]]] + [[Paragraph(_inline(c), sc) for c in r] for r in rows[1:]]
            n = len(rows[0])
            if lebar:
                tot = sum(lebar)
                cw = [lebar_hal * x / tot for x in lebar]
            else:
                pj = np.array([max(len(rows[i][j]) for i in range(len(rows))) for j in range(n)], dtype=float).clip(4, 38)
                cw = list(lebar_hal * pj / pj.sum())
            t = Table(data, colWidths=cw, repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), navy), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                                   ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#CBD5E1")),
                                   ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
            cap = [Paragraph(_inline(jd), S["tcap"])] if jd else []
            if len(rows) <= 22:
                el.append(KeepTogether(cap + [t, Spacer(1, 8)]))
            else:
                el += cap + [t, Spacer(1, 8)]

    def hal(canvas, doc):
        canvas.saveState()
        canvas.setFont("DJ", 7.5)
        canvas.setFillColor(colors.HexColor(GREY))
        canvas.drawString(2 * cm, 1.2 * cm, footer)
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Halaman {doc.page}")
        canvas.setStrokeColor(amber)
        canvas.setLineWidth(1.2)
        canvas.line(2 * cm, A4[1] - 1.4 * cm, A4[0] - 2 * cm, A4[1] - 1.4 * cm)
        canvas.restoreState()

    SimpleDocTemplate(path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.9 * cm, bottomMargin=1.9 * cm,
                      title=judul, author=ident.get("Mahasiswa", "")).build(el, onFirstPage=lambda c, d: None, onLaterPages=hal)


# ======================================================================================
# GRAFIK
# ======================================================================================
def _simpan(fig, folder, nama):
    p = os.path.join(folder, nama)
    fig.tight_layout()
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def fig_arsitektur(folder):
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.axis("off"), ax.set_xlim(0, 10), ax.set_ylim(0, 3.6)
    tahap = ["1 Penyimpanan\n& rules_config", "2 rules_config\n.json", "3 Generator\ndataset", "4 Cleaning +\nMesin FDSS",
             "5 SQLite WAL\n+ audit", "6 Laporan &\ngrafik", "7 Streamlit\n4 portal", "8 Deploy\nGitHub/Cloud"]
    for i, t in enumerate(tahap):
        x = .15 + i * 1.22
        ax.add_patch(plt.Rectangle((x, 2.0), 1.08, 1.2, fc=BLUE if i in (3, 4, 6) else "#E2E8F0", ec=NAVY, lw=1))
        ax.text(x + .54, 2.6, t, ha="center", va="center", fontsize=7, color="white" if i in (3, 4, 6) else NAVY)
        if i < 7: ax.annotate("", xy=(x + 1.2, 2.6), xytext=(x + 1.08, 2.6), arrowprops=dict(arrowstyle="->", color=NAVY))
    for i, (t, c) in enumerate([("Publik", GREEN), ("Calon Pendaftar", "#2563EB"), ("Operator", AMBER), ("Administrator", RED)]):
        x = 1.0 + i * 2.2
        ax.add_patch(plt.Rectangle((x, .3), 1.9, .8, fc=c, ec="none", alpha=.9))
        ax.text(x + .95, .7, t, ha="center", va="center", fontsize=8, color="white", weight="bold")
    ax.text(5, 1.45, "Empat portal berbasis peran membaca/menulis ke SQLite melalui fdss_engine.py", ha="center", fontsize=8, color=GREY)
    ax.annotate("", xy=(5, 1.2), xytext=(7.3, 2.0), arrowprops=dict(arrowstyle="->", color=GREY))
    return _simpan(fig, folder, "fig_arsitektur.png")


def fig_mf(cfg, folder):
    U = np.linspace(0, 1, 201)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
    for n, s in cfg["fuzzy_mf"]["input"].items(): ax[0].plot(U, E._mf(U, s), label=n, lw=2)
    ax[0].set_title("Fungsi keanggotaan INPUT (tiap dimensi C1–C4)"), ax[0].set_xlabel("skor dimensi ternormalisasi"), ax[0].legend()
    for n, s in cfg["fuzzy_mf"]["output"].items(): ax[1].plot(U, E._mf(U, s), label=n.replace("_", " "), lw=2)
    ax[1].set_title("Fungsi keanggotaan OUTPUT (Indeks Fuzzy)"), ax[1].set_xlabel("indeks"), ax[1].legend(fontsize=7)
    return _simpan(fig, folder, "fig_mf.png")


def fig_cleaning(prof, folder):
    d = prof[prof["Sel_Kosong"] > 0].sort_values("Sel_Kosong")
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    ax.barh(d.index, d["Sel_Kosong"], color=AMBER)
    ax.set_title("Sel kosong (NaN) per kolom sebelum cleaning"), ax.set_xlabel("jumlah sel")
    for i, v in enumerate(d["Sel_Kosong"]): ax.text(v + .1, i, str(int(v)), va="center", fontsize=8)
    return _simpan(fig, folder, "fig_cleaning.png")


def fig_jarak(ev, cfg, folder):
    ar = cfg["jarak_pusat_kota"]["aturan"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.1))
    ax[0].hist(ev[E.KOL_JARAK].astype(float), bins=30, color=BLUE)
    for b in [ar[0]["jarak_lebih_dari"], ar[1]["jarak_lebih_dari"], ar[2]["jarak_lebih_dari"], ar[3]["jarak_minimal"]]:
        ax[0].axvline(b, ls="--", c=AMBER)
    ax[0].set_title("Sebaran Jarak Pusat Kota (KM) + batas tingkat"), ax[0].set_xlabel("km")
    tier = ev[E.KOL_JARAK].astype(float).map(lambda x: E._tier_jarak(x, cfg))
    t = ev.assign(T=tier)[~ev.Flag_Gugur].groupby("T")["Indeks_Fuzzy"].agg(["mean", "count"]).reindex(["P1", "P2", "P3", "P4", "P5"])
    ax[1].bar(t.index, t["mean"], color=[GREEN, "#2563EB", AMBER, VIOLET, GREY])
    for i, (m, c) in enumerate(zip(t["mean"], t["count"])): ax[1].text(i, m + .01, f"n={int(c)}", ha="center", fontsize=8)
    ax[1].set_title("Rata-rata Indeks Fuzzy per tingkat jarak"), ax[1].set_ylabel("indeks")
    return _simpan(fig, folder, "fig_jarak.png")


def fig_respon(cfg, dims_base, folder):
    x, idx = respon_c2(cfg, dims_base)
    bs = E.hitung_batas_skor(cfg)
    lo2, hi2 = bs["dimensi"]["C2"]
    kemiringan = (hi2 - lo2) / (bs["skor_max"] - bs["skor_min"])
    x0 = dims_base[1]
    i0 = float(np.interp(x0, x, idx))
    saw = np.clip(i0 + kemiringan * (x - x0), 0, 1)
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    ax.plot(x, idx, c=BLUE, lw=2.4, label="FDSS (Mamdani + Centroid)")
    ax.plot(x, saw, c=AMBER, lw=2, ls="--", label="SAW linear (referensi)")
    ax.axvline(x0, c=GREY, ls=":"), ax.set_xlabel("skor dimensi C2 – Kerentanan Ekonomi (0–1), dimensi lain tetap"), ax.set_ylabel("indeks")
    ax.set_title("Respons indeks terhadap C2: non-linier & bergantung posisi (FDSS) vs linier (SAW)"), ax.legend()
    return _simpan(fig, folder, "fig_respon.png")


def fig_distribusi(ev, cfg, folder):
    l = ev[~ev.Flag_Gugur]
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 3.1), gridspec_kw={"width_ratios": [1.4, 1, 1]})
    ax[0].hist(l["Indeks_Fuzzy"], bins=25, color=BLUE)
    for n, v in cfg["fuzzy_membership"].items(): ax[0].axvline(v, ls="--", c=AMBER)
    ax[0].set_title("Distribusi Indeks Fuzzy + ambang"), ax[0].set_xlabel("indeks")
    ax[1].scatter(l["Skor_Pakar"], l["Indeks_Fuzzy"], s=9, c=l["Dim_C1"], cmap="viridis")
    ax[1].set_title("Skor pakar vs indeks"), ax[1].set_xlabel("Skor_Pakar")
    k = ev["Kategori_FDSS"].value_counts()
    ax[2].barh(k.index, k.values, color=[KAT_WARNA.get(i, GREY) for i in k.index])
    ax[2].set_title("Jumlah per kategori")
    for i, v in enumerate(k.values): ax[2].text(v + .3, i, str(v), va="center", fontsize=8)
    return _simpan(fig, folder, "fig_distribusi.png")


def fig_sens(S, skn, kunci, folder):
    rk = S["peringkat"]
    top = S["hasil"][skn[0]].loc[lambda d: ~d.Flag_Gugur].head(10)[kunci].tolist()
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9), gridspec_kw={"width_ratios": [1, 1.5]})
    im = ax[0].imshow(S["spearman"].values, vmin=min(.5, S["spearman"].values.min()), vmax=1, cmap="YlGnBu")
    ax[0].grid(False), ax[0].set_xticks(range(3)), ax[0].set_yticks(range(3))
    ax[0].set_xticklabels([s[:2] for s in skn]), ax[0].set_yticklabels([s[:2] for s in skn])
    for i in range(3):
        for j in range(3):
            v = S["spearman"].values[i, j]
            ax[0].text(j, i, f"{v:.3f}", ha="center", va="center", fontsize=9, color="white" if v > .8 else "black")
    ax[0].set_title("Korelasi peringkat Spearman ρ"), plt.colorbar(im, ax=ax[0], fraction=.046)
    for cid in top: ax[1].plot([0, 1, 2], rk.loc[cid, skn].values, marker="o", label=cid[-4:], lw=1.6)
    ax[1].invert_yaxis(), ax[1].set_xticks([0, 1, 2]), ax[1].set_xticklabels(["S1 Baseline", "S2 Ekonomi", "S3 Wilayah"])
    ax[1].set_ylabel("peringkat (1 = terbaik)"), ax[1].set_title("Pergeseran peringkat Top-10 baseline"), ax[1].legend(ncol=2, fontsize=7)
    return _simpan(fig, folder, "fig_sensitivitas.png")


def fig_geser(tab_bucket, folder):
    fig, ax = plt.subplots(figsize=(6.2, 3))
    tab_bucket.plot.bar(ax=ax, color=[AMBER, VIOLET], rot=0)
    ax.set_title("Rata-rata |pergeseran peringkat| menurut peringkat baseline"), ax.set_ylabel("posisi"), ax.set_xlabel("")
    return _simpan(fig, folder, "fig_geser.png")


def fig_saw(K, folder):
    t = K["tabel"]
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.7), gridspec_kw={"width_ratios": [1, 1.3]})
    ax[0].scatter(t["Peringkat_SAW"], t["Peringkat_FDSS"], s=10, c=BLUE)
    m = len(t)
    ax[0].plot([0, m], [0, m], "--", c=AMBER), ax[0].set_xlabel("peringkat SAW"), ax[0].set_ylabel("peringkat FDSS")
    ax[0].set_title(f"FDSS vs SAW (ρ = {K['rho']:.3f})")
    top = t.head(10)
    for _, r in top.iterrows(): ax[1].plot([0, 1], [r["Peringkat_FDSS"], r["Peringkat_SAW"]], marker="o", lw=1.6)
    for _, r in top.iterrows(): ax[1].text(1.03, r["Peringkat_SAW"], str(r.iloc[0])[-4:], fontsize=7, va="center")
    ax[1].invert_yaxis(), ax[1].set_xticks([0, 1]), ax[1].set_xticklabels(["Peringkat FDSS", "Peringkat SAW"]), ax[1].set_xlim(-.1, 1.25)
    ax[1].set_title("Top-10 FDSS: posisinya menurut SAW")
    return _simpan(fig, folder, "fig_fdss_saw.png")


# ======================================================================================
# ANALISIS TAMBAHAN
# ======================================================================================
def respon_c2(cfg, dims_base, n=101):
    x = np.linspace(0, 1, n)
    X = np.tile(np.asarray(dims_base, dtype=float), (n, 1))
    X[:, 1] = x
    c = E.inferensi_fuzzy(X, cfg)
    lo, hi = E._centroid_ujung(cfg)
    return x, np.clip((c - lo) / (hi - lo), 0, 1)


def contoh_hitung(ev, cfg):
    """Perhitungan langkah-demi-langkah untuk satu kandidat (peringkat ~25% teratas)."""
    l = ev[~ev.Flag_Gugur].reset_index(drop=True)
    r = l.iloc[max(int(len(l) * .25) - 1, 0)]
    dims = np.array([r[f"Dim_{d}"] for d in sorted(cfg["dimensi"])], dtype=float)
    mfi = list(cfg["fuzzy_mf"]["input"].items())
    mu = pd.DataFrame({d: [float(E._mf(np.array([dims[i]]), s)[0]) for _, s in mfi] for i, d in enumerate(sorted(cfg["dimensi"]))},
                      index=[n for n, _ in mfi]).T
    w = np.array([cfg["dimensi"][d]["bobot"] for d in sorted(cfg["dimensi"])])
    w = w / w.sum()
    nama_lv = ["rendah", "sedang", "tinggi"]
    out_nm = list(cfg["fuzzy_mf"]["output"])
    aturan = []
    for lv in np.ndindex(3, 3, 3, 3):
        kuat = min(mu.iloc[d, lv[d]] for d in range(4))
        if kuat > 1e-9:
            rr = 4.0 * float(np.dot(w, lv)) / 2.0
            aturan.append((", ".join(f"{d}={nama_lv[lv[i]]}" for i, d in enumerate(sorted(cfg["dimensi"]))), kuat, rr))
    ar = pd.DataFrame(aturan, columns=["Anteseden (AND = min)", "Kekuatan α", "Posisi konsekuen r (0–4)"]).sort_values("Kekuatan α", ascending=False)
    ar["Himpunan output"] = ar["Posisi konsekuen r (0–4)"].map(lambda v: out_nm[int(np.floor(v))].replace("_", " ") + (
        "" if abs(v - np.floor(v)) < 1e-9 else " + " + out_nm[min(int(np.floor(v)) + 1, 4)].replace("_", " ")))
    c = float(E.inferensi_fuzzy(dims[None, :], cfg)[0])
    lo, hi = E._centroid_ujung(cfg)
    idx = float(np.clip((c - lo) / (hi - lo), 0, 1))
    return {"row": r, "dims": dims, "mu": mu, "aturan": ar, "centroid": c, "c_lo": lo, "c_hi": hi, "indeks": idx}


def uji_otomatis(ctx):
    cfg, ev, S, df_bersih, df_raw = ctx["cfg"], ctx["ev"], ctx["S"], ctx["df_bersih"], ctx["df_raw"]
    l = ev[~ev.Flag_Gugur]
    komposit = (l["Indeks_Fuzzy"] * 10000).round() * 1e5 + l["Skor_Pakar"]
    harap = komposit.map(lambda v: 1 + int((komposit > v).sum()))
    g = ev[ev.Flag_Gugur]
    b0, b1 = ctx["b0"], ctx["b1"]
    db = ctx["db"]
    hasil = [
        ("Indeks_Fuzzy kandidat lolos berada di [0, 1]", bool(l["Indeks_Fuzzy"].between(0, 1).all()), f"min={l['Indeks_Fuzzy'].min():.4f}, maks={l['Indeks_Fuzzy'].max():.4f}"),
        ("Cleaning tidak menghapus baris pendaftar", len(df_bersih) == len(df_raw), f"{len(df_raw)} → {len(df_bersih)} baris"),
        ("Tidak ada sel kosong (NaN) setelah cleaning", int(df_bersih.isna().sum().sum()) == 0, f"NaN sisa = {int(df_bersih.isna().sum().sum())}"),
        ("SKOR_MAX ikut berubah saat bobot no_kip dinaikkan 100→150", abs((b1["skor_max"] - b0["skor_max"]) - 50) < 1e-9, f"{b0['skor_max']:.0f} → {b1['skor_max']:.0f}"),
        ("Kriteria ke-15 (Jarak Pusat Kota) terbaca untuk seluruh pendaftar", int(ev["Rincian_JSON"].str.contains("Jarak Pusat Kota").sum()) == len(ev), f"{len(ev)} dari {len(ev)} baris"),
        ("Kandidat Desil 5–10 berstatus GUGUR ADMINISTRATIF & tanpa peringkat", bool((g["Status_Peringkat"] == "GUGUR ADMINISTRATIF").all() and g["Peringkat"].isna().all()), f"{len(g)} kandidat gugur"),
        ("Peringkat = rank(method='min') atas Indeks_Fuzzy lalu Skor_Pakar (uji brute-force)", bool((l["Peringkat"].astype(int).values == harap.values).all()), f"{int(l['Peringkat'].duplicated(keep=False).sum())} kandidat berbagi peringkat"),
        ("Diagonal matriks Spearman = 1 dan simetris", bool(np.allclose(np.diag(S["spearman"].values), 1) and np.allclose(S["spearman"].values, S["spearman"].values.T)), "3×3"),
        ("Database SQLite berjalan dalam mode WAL", str(db["wal"]).lower() == "wal", f"journal_mode={db['wal']}"),
        ("Perubahan rules_config.json memicu Batch Re-Evaluation otomatis", bool(db["sync_terpicu"]), f"{db['sync_jumlah']} pendaftar dievaluasi ulang"),
        ("Auto-backup rules_config.json tersimpan sebelum perubahan", bool(db["backup"]), str(db["backup"])),
    ]
    return pd.DataFrame(hasil, columns=["Uji", "Lulus", "Bukti"]).assign(Lulus=lambda d: d["Lulus"].map({True: "LULUS", False: "GAGAL"}))


def _bucket_geser(S, skn):
    rk = S["peringkat"]
    r0 = rk[skn[0]]
    bucket = pd.cut(r0, [0, 10, 40, 80, 10_000], labels=["Top-10", "11–40", "41–80", ">80"])
    def _label(s):
        w = s.split()
        return f"{w[0]} {w[2]}" if len(w) > 2 else s
    hasil = pd.DataFrame({_label(s): (rk[s] - r0).abs().groupby(bucket, observed=True).mean() for s in skn[1:]})
    return hasil.round(2)


def _md_para(teks):
    return [x.strip() for x in teks.strip().split("\n\n") if x.strip()]


# ======================================================================================
# PEMBANGUN LAPORAN
# ======================================================================================
def bangun_laporan(ctx: dict, out_dir: str = ".") -> dict:
    cfg, ev, S, K, rev, lap = ctx["cfg"], ctx["ev"], ctx["S"], ctx["K"], ctx["rev"], ctx["lap"]
    NIM, NAMA = ctx["NIM"], ctx["NAMA"]
    skn, kunci = list(S["peringkat"].columns), S["kunci"]
    folder = os.path.join(out_dir, "laporan_gambar")
    os.makedirs(folder, exist_ok=True)
    l = ev[~ev.Flag_Gugur].reset_index(drop=True)
    N, n_gugur, n_lolos = len(ev), int(ev.Flag_Gugur.sum()), len(l)
    kat = ev["Kategori_FDSS"].value_counts()
    b0, b1 = ctx["b0"], ctx["b1"]
    fm = cfg["fuzzy_membership"]
    sp = S["spearman"].values
    rho_min, rho_max = sp[np.triu_indices(3, 1)].min(), sp[np.triu_indices(3, 1)].max()
    dok = Dok()

    # ---------- Ringkasan ----------
    dok.h1("Ringkasan Hasil")
    dok.p(f"Laporan ini menjawab seluruh butir Bagian A–D soal UAS secara berurutan. Seluruh angka dihitung dari dataset simulasi "
          f"sebanyak **{N} pendaftar** yang dibuat generator pada notebook, sehingga konsisten dengan kode (`fdss_engine.py`), "
          f"web Streamlit, dan notebook. Angka dapat berbeda antar-simulasi; yang dinilai adalah kelengkapan dan kebenaran jawaban.")
    dok.tabel(pd.DataFrame([
        ["Pendaftar / lolos administrasi / gugur (Desil 5–10)", f"{N} / {n_lolos} / {n_gugur}"],
        ["Kategori FDSS (lolos administrasi)", ", ".join(f"{k.title()}: {int(kat.get(k, 0))}" for k in ["SANGAT LAYAK", "LAYAK", "DIPERTIMBANGKAN", "KURANG LAYAK"])],
        ["SKOR_MIN / SKOR_MAX dinamis (15 kriteria)", f"{b0['skor_min']:.0f} / {b0['skor_max']:.0f}"],
        ["Korelasi Spearman ρ antar-skenario", f"{rho_min:.3f} – {rho_max:.3f} ({E.interpretasi_spearman(rho_min)})"],
        ["Korelasi Spearman ρ FDSS vs SAW / irisan Top-10", f"{K['rho']:.3f} / {K['irisan_top']} dari 10"],
        ["Kuota inti / kuota maksimum yang direkomendasikan", f"{ctx['kuota']} / {ctx['kuota_maks']}"],
        ["Kandidat zona abu-abu (DIPERTIMBANGKAN) untuk visitasi", f"{ctx['n_abu']}"],
    ], columns=["Indikator", "Nilai"]), "Tabel 1. Ringkasan indikator utama", [5, 4])

    # ---------- Pendahuluan ----------
    dok.h1("1. Pendahuluan & Arsitektur Sistem")
    dok.h2("1.1 Studi kasus & tujuan")
    dok.p("Peran: Lead Decision Systems Engineer Universitas Lembah Dempo. Purwarupa baseline (FDSS KIP-Kuliah berbasis web, 8 tahap) "
          "diaudit, dimodifikasi, dan diuji. Tujuan: (1) menutup empat celah teknis hasil code review; (2) membangun mesin fuzzy sejati "
          "dengan 15 kriteria; (3) menyediakan web empat portal; (4) menguji sensitivitas dan menyusun rekomendasi bagi pimpinan.")
    dok.h2("1.2 Lima belas kriteria & empat dimensi")
    rows = []
    for nm, s in cfg["struktur_kriteria"].items():
        lo, hi = E.batas_kriteria(cfg, nm)
        rows.append([nm, f"{s['dimensi']} – {cfg['dimensi'][s['dimensi']]['nama']}", {"khusus": "kartu/status", "desil": "desil", "tier": "tingkat prioritas"}[s["tipe"]], f"{lo:.0f} – {hi:.0f}"])
    dok.tabel(pd.DataFrame(rows, columns=["Kriteria", "Dimensi", "Jenis", "Poin (min–maks)"]), "Tabel 2. Struktur kriteria dibaca dari rules_config.json", [3, 6, 2.4, 2.4], kecil=True)
    dok.tabel(pd.DataFrame([[d, v["nama"], f"{v['bobot']:.0%}", f"{b0['dimensi'][d][0]:.0f} – {b0['dimensi'][d][1]:.0f}"] for d, v in sorted(cfg["dimensi"].items())],
                           columns=["Dimensi", "Nama", "Bobot dimensi (FDSS)", "Rentang poin"]), "Tabel 3. Empat dimensi FDSS", [1.2, 6, 2.4, 2.4])
    dok.h2("1.3 Arsitektur 8 tahap & empat portal")
    dok.gambar(fig_arsitektur(folder), "Gambar 1. Arsitektur sistem: pipeline 8 tahap dan empat portal berbasis peran", 16.5)
    dok.h2("1.4 Peta jawaban soal → bagian laporan → kode")
    dok.tabel(pd.DataFrame([
        ["A.1", "Audit hardcoded SKOR_MIN/MAX + rumus dinamis", "Bagian 2.1–2.2", "hitung_batas_skor()"],
        ["A.2", "FDSS vs SAW vs TOPSIS", "Bagian 2.3", "evaluate_dataframe(), hitung_saw()"],
        ["B.1", "Data profiling & cleaning", "Bagian 3.1", "profil_data(), bersihkan_data()"],
        ["B.2", "Kriteria ke-15 Jarak Pusat Kota", "Bagian 3.2", "_tier_jarak(), rules_config.json"],
        ["B.3", "Fuzzy sejati trapmf/trimf + Centroid", "Bagian 3.3", "trapmf(), trimf(), inferensi_fuzzy()"],
        ["B.4", "Tie-breaking ranking", "Bagian 3.4", "beri_peringkat()"],
        ["B.5", "Sinkron DB WAL + audit trail", "Bagian 3.5", "reevaluasi_massal(), sinkronkan_jika_aturan_berubah()"],
        ["C.1–C.4", "Web empat portal", "Bagian 4", "app.py"],
        ["D.1", "Sensitivitas 3 skenario + Spearman", "Bagian 5.1", "jalankan_sensitivitas()"],
        ["D.2", "FDSS vs SAW + rank reversal", "Bagian 5.2", "bandingkan_fdss_saw()"],
        ["D.3", "Executive Summary", "Bagian 5.3", "notebook, sel D.3"],
    ], columns=["Butir", "Pertanyaan", "Dijawab di", "Implementasi"]), "Tabel 4. Pemetaan butir soal", [1.3, 6, 2.6, 6], kecil=True)

    # ---------- BAGIAN A ----------
    dok.pb()
    dok.h1("2. BAGIAN A — Code Review, Diagnostik & Audit Arsitektur")
    dok.h2("2.1 Audit logika matematis & kerentanan hardcoded (A.1)")
    dok.p("Baseline menghitung `indeks = clip((skor − 115) / (810 − 115), 0, 1)`. Konstanta 115 dan 810 hanyalah hasil penjumlahan bobot "
          "pada saat kode ditulis, bukan turunan dari `rules_config.json`. Kerentanannya secara teknis:")
    dok.ul([
        "**Saturasi atas (clip).** Bila Admin menaikkan bobot (mis. `no_kip` 100→150) atau menambah kriteria, skor riil dapat melampaui 810. "
        "Semua skor di atas batas dipotong menjadi indeks 1,0 sehingga **kandidat berbeda mendapat indeks sama** dan informasi pembeda hilang.",
        "**Bias skala saat kriteria ditambah.** Penyebut tetap, pembilang bertambah: seluruh indeks naik tanpa dasar dan ambang 0,75/0,55/0,40 bergeser diam-diam.",
        "**Bias bawah saat bobot diturunkan.** Skor maksimum riil < 810 sehingga indeks 1,0 tak pernah tercapai dan kategori SANGAT LAYAK sulit terbentuk.",
        "**Skala tidak komparabel.** Dua konfigurasi bobot memakai penyebut yang sama sehingga analisis sensitivitas (Bagian D) menjadi tidak valid.",
    ])
    n_sat = int((l["Skor_Pakar"] > 810).sum())
    skor_tertinggi = float(l["Skor_Pakar"].max())
    cfg150 = copy.deepcopy(cfg)
    cfg150["bobot_khusus"]["no_kip"] = 150
    l150 = E.evaluate_dataframe(ctx["df_bersih"], cfg150)
    l150 = l150[~l150.Flag_Gugur]
    sat150 = l150[l150["Skor_Pakar"] > 810]
    bukti = (f"**Bukti pada data simulasi.** Pada konfigurasi standar (15 kriteria) skor pakar tertinggi adalah **{skor_tertinggi:.0f}** dan "
             f"**{n_sat} kandidat** melewati 810, sehingga saturasi belum tampak. ")
    if len(sat150) >= 2 and sat150["Skor_Pakar"].nunique() >= 2:
        bukti += (f"Namun bila bobot `no_kip` dinaikkan menjadi 150 (contoh pada soal), skor tertinggi menjadi **{l150['Skor_Pakar'].max():.0f}** dan "
                  f"**{len(sat150)} kandidat** (dengan {sat150['Skor_Pakar'].nunique()} skor berbeda) melampaui 810; pada rumus baseline semuanya dipotong menjadi "
                  f"indeks 1,0 sehingga tidak dapat dibedakan, sedangkan rumus dinamis tetap membedakannya.")
    elif len(sat150) == 1:
        lebih = float(sat150["Skor_Pakar"].iloc[0]) - 810
        bukti += (f"Namun bila bobot `no_kip` dinaikkan menjadi 150 (contoh pada soal), skor tertinggi menjadi **{l150['Skor_Pakar'].max():.0f}** dan "
                  f"**1 kandidat** melampaui 810. Pada rumus baseline skornya dipotong menjadi indeks 1,0 sehingga keunggulan **{lebih:.0f} poin** hilang dan ia tidak "
                  f"dapat dibedakan dari kandidat yang bernilai tepat 810; rumus dinamis tetap membedakannya (Tabel 5).")
    else:
        bukti += "Bahkan dengan `no_kip` = 150 belum ada kandidat yang melewati 810 pada dataset ini; risiko tetap nyata untuk dataset/bobot lain (Tabel 5–6)."
    dok.p(bukti)
    tabel_skor = pd.DataFrame({
        "Skor": [810, 860, 890],
        "Indeks baseline (115–810)": [float(np.clip((s - 115) / 695, 0, 1)) for s in (810, 860, 890)],
        f"Indeks dinamis ({b1['skor_min']:.0f}–{b1['skor_max']:.0f}, bobot KIP 150)": [(s - b1["skor_min"]) / (b1["skor_max"] - b1["skor_min"]) for s in (810, 860, 890)]})
    dok.tabel(tabel_skor, "Tabel 5. Saturasi baseline vs indeks dinamis (bobot no_kip dinaikkan menjadi 150)", [2, 4, 5])
    bsk = {nm: E.hitung_batas_skor(E.cfg_skenario(cfg, p)) for nm, p in E.SKENARIO_UAS.items()}
    dok.tabel(pd.DataFrame([[nm, f"{v['skor_min']:.1f}", f"{v['skor_max']:.1f}", "115 / 810"] for nm, v in bsk.items()],
                           columns=["Skenario bobot", "SKOR_MIN dinamis", "SKOR_MAX dinamis", "Konstanta baseline"]),
              "Tabel 6. Batas skor berubah mengikuti skenario bobot; konstanta baseline tidak", [5, 2.5, 2.5, 2.5])
    dok.h2("2.2 Rumus SKOR_MIN dan SKOR_MAX dinamis (A.1)")
    dok.p("Misalkan K = himpunan kriteria pada `cfg['struktur_kriteria']`; T_k = himpunan tingkat prioritas kriteria k; w_t = bobot tingkat t "
          "(`bobot_prioritas_umum`); a_k = jumlah anggota (ayah+ibu = 2, lainnya 1); m_k = pengali bobot skenario (default 1).")
    dok.kotak("**SKOR_MIN = Σ_k  m_k · a_k · min_{t ∈ T_k} w_t**")
    dok.kotak("**SKOR_MAX = Σ_k  m_k · a_k · max_{t ∈ T_k} w_t**")
    dok.p("Kriteria kartu/status (DTSEN, KIP, KKS): min = 0, maks = bobot di `bobot_khusus`. Desil: min = 0, maks = bobot desil tertinggi. "
          "Per dimensi d: x_d = clip((S_d − S_d_min) / (S_d_max − S_d_min), 0, 1), dengan penjumlahan terbatas pada kriteria dimensi d.")
    kr = pd.DataFrame([[nm, s["dimensi"], *E.batas_kriteria(cfg, nm)] for nm, s in cfg["struktur_kriteria"].items()], columns=["Kriteria", "Dimensi", "Min", "Maks"])
    kr.loc[len(kr)] = ["TOTAL", "-", kr["Min"].sum(), kr["Maks"].sum()]
    dok.tabel(kr, "Tabel 7. Penerapan rumus pada konfigurasi standar (dibaca langsung dari cfg)", [4, 1.5, 1.5, 1.5], kecil=True)
    jml = " + ".join(f"{v:.0f}" for v in kr["Maks"].iloc[:-1])
    cfg14 = {**cfg, "struktur_kriteria": {k: v for k, v in cfg["struktur_kriteria"].items() if k != "Jarak Pusat Kota"}}
    b14 = E.hitung_batas_skor(cfg14)
    dok.p(f"Contoh: SKOR_MAX = {jml} = **{b0['skor_max']:.0f}**. Tanpa kriteria ke-15, rumus yang sama menghasilkan SKOR_MAX = **{b14['skor_max']:.0f}** "
          f"(cocok dengan konstanta baseline 810) dan SKOR_MIN = **{b14['skor_min']:.0f}**"
          + (" (cocok dengan konstanta 115)." if abs(b14['skor_min'] - 115) < 1e-9 else
             f", berbeda dari konstanta 115 pada baseline. Selisih ini menunjukkan konstanta hardcoded tidak dapat diverifikasi terhadap konfigurasi bobot dan karenanya berisiko."))
    dok.h3("Ringkasan audit empat temuan code review")
    dok.tabel(pd.DataFrame([
        ["1. Fuzzifikasi masih min-max linear; SKOR_MAX hardcoded", "Indeks linear, bukan fuzzy sejati; batas tak dinamis", "trapmf/trimf, 81 aturan Mamdani, Centroid; batas skor dinamis", "inferensi_fuzzy(), hitung_batas_skor()"],
        ["2. NaN/typo lapangan tidak ditangani", "Skor bias / kategori gagal terdeteksi", "Profiling NaN, strip, normalisasi huruf & ejaan, isi 'Tidak Diketahui', imputasi median jarak", "profil_data(), bersihkan_data()"],
        ["3. Tidak ada sensitivitas & komparasi metode", "Stabilitas peringkat tak teruji", "3 skenario bobot, Spearman ρ, FDSS vs SAW, rank reversal", "jalankan_sensitivitas(), bandingkan_fdss_saw()"],
        ["4. Peringkat tie tidak adil; tak ada What-If", "Peringkat berbasis index+1 tanpa menangani skor kembar", "rank(method='min') atas indeks lalu skor; gugur ≠ peringkat; What-If interaktif", "beri_peringkat(), simulasi_what_if(), app.py"],
    ], columns=["Temuan", "Dampak", "Perbaikan", "Lokasi kode"]), "Tabel 8. Status perbaikan temuan audit", [4, 3.2, 5, 3.6], kecil=True)

    dok.h2("2.3 Evaluasi ketepatan metode: FDSS vs SAW vs TOPSIS (A.2)")
    dok.p("**Ambiguitas batas penghasilan & kondisi hunian.** Kategori seperti 'Rp 2.500.000' versus 'Rp 2.500.001' atau 'Sederhana' versus 'Menengah' "
          "adalah variabel linguistik tanpa batas tegas. SAW dan TOPSIS memperlakukan skor kriteria sebagai bilangan tegas yang dijumlahkan "
          "(SAW) atau diukur jaraknya ke solusi ideal (TOPSIS), sehingga perbedaan satu langkah tingkat selalu bernilai konstan dan kekurangan pada satu "
          "dimensi dapat ditutup penuh oleh dimensi lain (*fully compensatory*).")
    dok.p("FDSS memetakan skor tiap dimensi ke himpunan *rendah/sedang/tinggi* yang saling tumpang-tindih, lalu memutuskan melalui 81 aturan IF–THEN. Akibatnya: "
          "(1) respons indeks bersifat **non-linier dan bergantung posisi** terhadap perubahan dimensi (Gambar 2, Tabel 9); (2) pengaruh dimensi dikendalikan **bobot dimensi eksplisit** "
          "dan aturan, bukan oleh banyaknya poin yang kebetulan dimiliki suatu dimensi; (3) logikanya dapat dijelaskan (aturan IF–THEN) kepada pendaftar dan Rektorat; "
          "(4) TOPSIS rentan *rank reversal* ketika alternatif ditambah atau dikurangi, sedangkan indeks FDSS dihitung per kandidat secara independen.")
    dims_med = np.array([l[f"Dim_{d}"].median() for d in sorted(cfg["dimensi"])])
    dok.gambar(fig_respon(cfg, dims_med, folder), "Gambar 2. Respons indeks terhadap C2 (dimensi lain = median data): FDSS non-linier vs SAW linier", 11.5)
    bs0 = E.hitung_batas_skor(cfg)
    lo2, hi2 = bs0["dimensi"]["C2"]
    langkah = float(cfg["bobot_prioritas_umum"]["P3"] - cfg["bobot_prioritas_umum"]["P4"])
    dx = langkah / (hi2 - lo2)
    xs, idx = respon_c2(cfg, dims_med)
    baris = []
    for x0 in (0.1, 0.3, 0.5, 0.7, 0.9):
        d_fdss = float(np.interp(min(x0 + dx, 1), xs, idx) - np.interp(x0, xs, idx))
        baris.append([x0, langkah / (bs0["skor_max"] - bs0["skor_min"]), d_fdss])
    dok.tabel(pd.DataFrame(baris, columns=["Posisi C2 (x)", "ΔIndeks SAW (konstan)", "ΔIndeks FDSS"]),
              f"Tabel 9. Efek satu langkah tingkat (P3→P4 = {langkah:.0f} poin) pada C2 di berbagai posisi", [3, 3, 3])
    d_saw = baris[0][1]
    d_mid = max(baris, key=lambda b: b[2])
    d_end = baris[-1][2]
    dok.p(f"Satu langkah tingkat selalu menggeser skor SAW sebesar {d_saw:.4f}, sedangkan pada FDSS efeknya bergantung posisi C2: terbesar pada x = {d_mid[0]:.1f} "
          f"({d_mid[2]:.4f}, sekitar {d_mid[2] / d_saw:.1f}× SAW) dan hanya {d_end:.4f} pada x = {baris[-1][0]:.1f}. FDSS tidak memperlakukan setiap langkah tingkat sama: "
          "sensitif di zona transisi (sedang) dan tumpul di ujung ekstrem, sesuai sifat himpunan yang tumpang-tindih.")
    dok.kotak("**Batasan yang perlu dinyatakan secara jujur.** Pada implementasi ini fuzzifikasi dilakukan pada level **dimensi**; penetapan tingkat prioritas tiap kriteria "
              "(mis. batas Rp 2.500.000) masih tegas. Penghalusan di level kriteria (MF atas penghasilan dalam rupiah) adalah pengembangan lanjutan yang layak. "
              "Bobot dimensi dan bentuk kurva keanggotaan adalah **asumsi pakar** yang perlu divalidasi (mis. AHP/Delphi) sebelum dipakai untuk keputusan nyata.")

    # ---------- BAGIAN B ----------
    dok.pb()
    dok.h1("3. BAGIAN B — Modifikasi Engine FDSS & Pipeline Data")
    dok.h2("3.1 Data profiling & data cleaning otomatis (B.1)")
    dok.p(f"Modul `profil_data()` mendeteksi sel kosong; `bersihkan_data()` merapikan spasi (`strip`, spasi ganda), menyeragamkan huruf dan ejaan terhadap "
          f"opsi baku (alias typo + pencocokan `difflib`), mengisi kolom teks kosong dengan **'Tidak Diketahui'** tanpa menghapus baris, dan mengimputasi jarak kosong "
          f"dengan median. Pada dataset lapangan simulasi ({lap['jumlah_baris']} baris): **{lap['sel_kosong_awal']} sel kosong** terdeteksi, "
          f"**{lap['sel_dirapikan']} sel dirapikan**, **{lap['sel_diisi_tidak_diketahui']} sel diisi 'Tidak Diketahui'**, "
          f"**{lap['jarak_diimputasi']} nilai jarak diimputasi** (median {lap.get('jarak_median_imputasi', '-')} km). Tidak ada baris yang dihapus.")
    dok.gambar(fig_cleaning(ctx["prof"], folder), "Gambar 3. Sel kosong per kolom sebelum cleaning", 10)
    ct = ctx["contoh_cleaning"]
    dok.tabel(ct, "Tabel 10. Contoh transformasi cleaning (sebelum → sesudah)", [3, 4, 4])
    dok.p("Nilai kosong pada kriteria dinilai **konservatif** (poin tingkat terendah) dan ditandai pada `Keterangan_Pakar` serta kolom `Jumlah_Data_Kosong` "
          f"agar tidak menaikkan skor secara bias; terdapat **{int((ev['Jumlah_Data_Kosong'] > 0).sum())} kandidat** dengan data tidak lengkap yang wajib diverifikasi berkas.")

    dok.h2("3.2 Kriteria ke-15: Jarak Pusat Kota (B.2)")
    ar = cfg["jarak_pusat_kota"]["aturan"]
    bu = cfg["bobot_prioritas_umum"]
    dok.tabel(pd.DataFrame([
        [f"> {ar[0]['jarak_lebih_dari']} km", "Prioritas Utama (P1)", bu["P1"]], [f"{ar[1]['jarak_lebih_dari'] + 1}–{ar[0]['jarak_lebih_dari']} km", "Prioritas Kedua (P2)", bu["P2"]],
        [f"{ar[2]['jarak_lebih_dari'] + 1}–{ar[1]['jarak_lebih_dari']} km", "Prioritas Ketiga (P3)", bu["P3"]],
        [f"{ar[3]['jarak_minimal']}–{ar[2]['jarak_lebih_dari']} km", "Prioritas Keempat (P4)", bu["P4"]], [f"< {ar[3]['jarak_minimal']} km", "Prioritas Kelima (P5)", bu["P5"]]],
        columns=["Jarak ke pusat kota", "Prioritas", "Poin"]), "Tabel 11. Aturan kriteria ke-15 di rules_config.json", [3, 4, 2])
    dok.gambar(fig_jarak(ev, cfg, folder), "Gambar 4. Sebaran jarak dan rata-rata indeks per tingkat jarak", 16.5)
    dok.p("Kriteria ini masuk ke dimensi C4 dan otomatis ikut dalam SKOR_MAX dinamis (kenaikan +30 poin). Makin jauh domisili dari pusat kota Pagar Alam, "
          "makin tinggi prioritas afirmasi wilayah.")

    dok.h2("3.3 Mesin inferensi fuzzy sejati & defuzzifikasi Centroid (B.3)")
    dok.p("Alur: (1) skor tiap dimensi C1–C4 dinormalisasi ke [0,1] dengan batas dinamis; (2) **fuzzifikasi** dengan `trapmf` (rendah, tinggi) dan `trimf` (sedang); "
          "(3) **81 aturan** Mamdani (AND = min); konsekuen tiap aturan ditempatkan pada posisi r = 4·Σ(w_d·level_d)/2 di antara lima himpunan output "
          "(derajat dibagi ke dua himpunan bertetangga bila r tak bulat); (4) agregasi (max); (5) **defuzzifikasi Centroid**; "
          "(6) kalibrasi ke [0,1] memakai centroid skenario ekstrem (seluruh dimensi = 0 dan = 1).")
    dok.gambar(fig_mf(cfg, folder), "Gambar 5. Fungsi keanggotaan input dan output", 16.5)
    mf_rows = [[f"input: {n}", s["tipe"], str(s.get("abcd", s.get("abc")))] for n, s in cfg["fuzzy_mf"]["input"].items()] + \
              [[f"output: {n.replace('_', ' ')}", s["tipe"], str(s.get("abcd", s.get("abc")))] for n, s in cfg["fuzzy_mf"]["output"].items()]
    dok.tabel(pd.DataFrame(mf_rows, columns=["Himpunan", "Tipe", "Parameter"]), "Tabel 12. Parameter fungsi keanggotaan (rules_config.json)", [4, 2, 5], kecil=True)
    cx = contoh_hitung(ev, cfg)
    r = cx["row"]
    dok.h3(f"Contoh perhitungan langkah demi langkah — {r[kunci]}")
    dok.p("Dimensi ternormalisasi: " + ", ".join(f"{d} = {v:.3f}" for d, v in zip(sorted(cfg['dimensi']), cx['dims'])) + ".")
    dok.tabel(cx["mu"].round(3).reset_index().rename(columns={"index": "Dimensi"}), "Tabel 13. Derajat keanggotaan μ tiap dimensi", [2, 2, 2, 2])
    dok.tabel(cx["aturan"].head(6).reset_index(drop=True), f"Tabel 14. Enam aturan dengan kekuatan tertinggi dari {len(cx['aturan'])} aturan yang aktif", [6, 1.8, 2.2, 4], kecil=True)
    dok.p(f"Centroid agregasi = **{cx['centroid']:.4f}**; centroid ekstrem: batas bawah = {cx['c_lo']:.4f}, batas atas = {cx['c_hi']:.4f}. "
          f"Indeks = (centroid − bawah)/(atas − bawah) = **{cx['indeks']:.4f}**, sama dengan keluaran engine (**{r['Indeks_Fuzzy']:.4f}**).")
    sk = ctx["skfuzzy"]
    dok.p("**Validasi silang dengan scikit-fuzzy:** " + (
        f"fungsi keanggotaan NumPy identik dengan `skfuzzy.trapmf/trimf`; contoh centroid manual {sk['manual']:.5f} vs `skfuzzy.defuzz` {sk['skfuzzy']:.5f}."
        if sk["status"] == "sama" else "scikit-fuzzy tidak terpasang pada lingkungan ini sehingga validasi silang dilewati (mesin memakai NumPy murni)." if sk["status"] == "tidak_terpasang"
        else "ditemukan perbedaan dengan skfuzzy; periksa parameter."))
    dok.gambar(fig_distribusi(ev, cfg, folder), "Gambar 6. Distribusi Indeks Fuzzy, hubungan dengan skor pakar, dan jumlah kandidat per kategori", 16.5)
    dok.p(f"Indeks kandidat lolos berada pada rentang [{l['Indeks_Fuzzy'].min():.4f}, {l['Indeks_Fuzzy'].max():.4f}] (valid dalam [0,1]). "
          f"Korelasi Spearman skor pakar vs indeks = {l[['Skor_Pakar', 'Indeks_Fuzzy']].corr(method='spearman').iloc[0, 1]:.3f}: monoton tetapi tidak identik, "
          "karena FDSS mengaplikasikan bobot dimensi dan aturan non-linier.")

    dok.h2("3.4 Pemeringkatan dengan tie-breaking (B.4)")
    dup = int(l["Peringkat"].duplicated(keep=False).sum())
    dok.p("Kandidat lolos (`Flag_Gugur == False`) diperingkat dengan `rank(ascending=False, method='min')` pada kunci komposit "
          "**Indeks_Fuzzy (4 desimal) lalu Skor_Pakar**; skor yang benar-benar kembar mendapat peringkat sama dan peringkat berikutnya melompat (1, 1, 3). "
          f"Kandidat Desil 5–10 berstatus **'GUGUR ADMINISTRATIF'** tanpa peringkat sehingga tidak merusak urutan kandidat valid. "
          f"Pada data ini: {n_lolos} kandidat berperingkat, {n_gugur} gugur, dan {dup} kandidat berbagi peringkat.")
    ilus = E.beri_peringkat(pd.DataFrame({"Flag_Gugur": [False, False, False, False, True], "Indeks_Fuzzy": [.5, .5, .5, .4, 0], "Skor_Pakar": [300, 300, 280, 200, 500]}))
    dok.tabel(ilus[["Indeks_Fuzzy", "Skor_Pakar", "Flag_Gugur", "Peringkat", "Status_Peringkat"]], "Tabel 15. Ilustrasi tie-breaking (data buatan): indeks kembar dipisahkan skor pakar; yang benar-benar kembar berbagi peringkat", [2, 2, 2, 2, 3])
    top = ev[~ev.Flag_Gugur].head(10)[["Peringkat", kunci, "Nama Siswa", "Skor_Pakar", "Indeks_Fuzzy", "Kategori_FDSS"]]
    top.columns = ["Rank", "No. Pendaftaran", "Nama", "Skor Pakar", "Indeks", "Kategori"]
    dok.tabel(top, "Tabel 16. Top-10 kandidat FDSS (skenario baseline)", [1.2, 3.2, 4.2, 2, 1.8, 3.2])

    dok.h2("3.5 Sinkronisasi SQLite (WAL) & audit trail (B.5)")
    db = ctx["db"]
    dok.p(f"Database berjalan pada mode **{str(db['wal']).upper()}** (`busy_timeout` 30 detik) sehingga pembacaan portal publik tidak terblokir oleh penulisan. "
          f"Lima tabel inti: `calon_pendaftar`, `hasil_evaluasi_fdss`, `calon_penerima`, `penetapan_final`, `users`; tabel pendukung: `sistem_meta`, `audit_log`, `dokumen_pendaftar`. "
          f"`sinkronkan_jika_aturan_berubah()` membandingkan hash SHA-256 `rules_config.json` dengan `sistem_meta`; bila berbeda, **Batch Re-Evaluation** menghitung ulang "
          f"seluruh pendaftar ke `hasil_evaluasi_fdss` (UPSERT, data pendaftar tidak dihapus) dan mencatat timestamp terakhir.")
    dok.tabel(pd.DataFrame([
        ["Evaluasi awal", f"{db['h1_jumlah']} pendaftar", db["h1_waktu"]],
        ["Perubahan aturan oleh Admin (P1: 30→40, P2: 25→28)", f"backup otomatis: {db['backup']}", "-"],
        ["Batch Re-Evaluation otomatis terpicu", f"{db['sync_jumlah']} pendaftar; {db['ubah_n']} indeks berubah", db["last_eval"]]],
        columns=["Langkah", "Hasil", "Timestamp"]), "Tabel 17. Demonstrasi sinkronisasi otomatis", [5, 5, 3])
    if db.get("audit") is not None and len(db["audit"]):
        dok.tabel(db["audit"], "Tabel 18. Cuplikan audit_log", [3, 2, 2, 7], kecil=True)

    # ---------- BAGIAN C ----------
    dok.pb()
    dok.h1("4. BAGIAN C — Aplikasi Web Interaktif Streamlit (4 Portal)")
    dok.p("Aplikasi (`app.py`) hanya mengurus antarmuka; seluruh perhitungan dan akses data berada di `fdss_engine.py`. Deploy melalui GitHub ke Streamlit Community Cloud "
          f"({ctx.get('url_streamlit', 'tautan diisi setelah deploy')}).")
    dok.tabel(pd.DataFrame([
        ["C.1 Publik & Transparansi", "KPI pendaftar; grafik distribusi keputusan FDSS; pengumuman SK dengan nama tersamar; cek status via No_Pendaftaran dengan NIK tersamar; halaman metodologi"],
        ["C.2 Calon Pendaftar", "Registrasi mandiri; formulir 4 bagian dengan **pratinjau FDSS real-time** (gauge, perkiraan peringkat, 4 dimensi); simpan ke SQLite; hasil & radar; unggah dokumen"],
        ["C.3 Operator Kemahasiswaan", "Verifikasi berkas (satuan/massal) + dokumen; **Simulasi What-If** (geser ambang fuzzy_membership + kuota, kurva indeks); ekspor nominasi ke `calon_penerima`; daftar visitasi; import Excel + cleaning"],
        ["C.4 Administrator", "Editor visual bobot dengan **pratinjau dampak sebelum simpan**; **auto-backup** ke `05_SISTEM_UPDATE_AMAN`; **Batch Re-Evaluation**; penerbitan SK ke `penetapan_final`; audit trail; akun & backup"],
    ], columns=["Portal (butir soal)", "Fitur yang diimplementasikan"]), "Tabel 19. Pemenuhan butir Bagian C", [3, 11], kecil=True)
    dok.h3("Keamanan, privasi, dan keandalan")
    dok.ul(["Password disimpan dengan PBKDF2-SHA256 + salt; batas 5 percobaan login per sesi; setiap pengguna dapat mengganti password.",
            "Privasi: NIK dan nama disamarkan di portal publik; berkas unggahan dibatasi PDF/JPG/PNG ≤ 3 MB dan dibaca hanya dari folder dokumen (cegah path traversal).",
            "Kueri SQL berparameter (tanpa interpolasi string) untuk mencegah SQL injection; penulisan `rules_config.json` atomik (`os.replace`) dengan backup sebelum timpa.",
            "Keterbatasan: penyimpanan Streamlit Community Cloud bersifat sementara, sehingga backup `.db` perlu diunduh berkala dari Portal Administrator."])
    dok.h3("Uji otomatis engine (dijalankan pada notebook)")
    uo = uji_otomatis(ctx)
    dok.tabel(uo, "Tabel 20. Hasil uji otomatis", [7, 1.6, 5], kecil=True)
    dok.p(f"**{int((uo['Lulus'] == 'LULUS').sum())} dari {len(uo)} uji lulus.** Uji antarmuka web (klik tiap portal) dilakukan manual saat deploy; "
          "daftar akun demo tercantum di README repositori.")

    # ---------- BAGIAN D ----------
    dok.pb()
    dok.h1("5. BAGIAN D — Analisis Sensitivitas & Rekomendasi Manajerial")
    dok.h2("5.1 Pengujian sensitivitas bobot (D.1)")
    dok.tabel(pd.DataFrame([
        ["S1 Baseline", "Bobot standar rules_config.json", f"{bsk['S1 Baseline']['skor_max']:.0f}"],
        ["S2 Afirmasi Ekonomi Ekstrem", "Pekerjaan & Penghasilan Ortu +50% (×1,5); No. KIP & No. KKS −30% (×0,7)", f"{bsk['S2 Afirmasi Ekonomi Ekstrem']['skor_max']:.1f}"],
        ["S3 Afirmasi Wilayah Pelosok", "Jarak Pusat Kota +100% (×2,0)", f"{bsk['S3 Afirmasi Wilayah Pelosok']['skor_max']:.0f}"]],
        columns=["Skenario", "Perubahan bobot", "SKOR_MAX dinamis"]), "Tabel 21. Tiga skenario pengujian pada dataset yang sama", [4, 8, 2.5])
    comp = pd.DataFrame({"Peringkat": range(1, 11)})
    for s in skn:
        h = S["hasil"][s]
        t10 = h[~h.Flag_Gugur].head(10)
        comp[s[:2]] = [f"{a[-4:]} · {b:.3f}" for a, b in zip(t10[kunci], t10["Indeks_Fuzzy"])]
    dok.tabel(comp, "Tabel 22. Perbandingan Top-10 (4 digit akhir No_Pendaftaran · Indeks Fuzzy)", [1.6, 3, 3, 3])
    spdf = S["spearman"].copy()
    spdf.index = spdf.columns = [s[:2] for s in skn]
    dok.tabel(spdf.round(4).reset_index().rename(columns={"index": "ρ Spearman"}), "Tabel 23. Matriks korelasi peringkat Spearman antar-skenario (kandidat lolos di semua skenario)", [2, 2, 2, 2])
    dok.gambar(fig_sens(S, skn, kunci, folder), "Gambar 7. Heatmap Spearman ρ dan pergeseran peringkat Top-10 baseline", 16.5)
    bk = _bucket_geser(S, skn)
    bk.index.name = "Peringkat baseline"
    dok.tabel(bk.reset_index(), "Tabel 24. Rata-rata |pergeseran peringkat| menurut kelompok peringkat baseline", [3, 3, 3])
    dok.gambar(fig_geser(bk, folder), "Gambar 8. Pergeseran peringkat per kelompok", 9)
    rk = S["peringkat"]
    for s in skn[1:]:
        d = (rk[s] - rk[skn[0]]).dropna()
        mv = d.reindex(d.abs().sort_values(ascending=False).index).head(5)
        dok.tabel(pd.DataFrame({"No_Pendaftaran": mv.index, f"Peringkat {skn[0][:2]}": rk.loc[mv.index, skn[0]].astype(int).values,
                                f"Peringkat {s[:2]}": rk.loc[mv.index, s].astype(int).values, "Δ": mv.astype(int).values}),
                  f"Tabel 25.{skn.index(s)}. Lima kandidat dengan pergeseran terbesar pada {s}", [4, 2.5, 2.5, 1.5], kecil=True)
    t_base = set(S["hasil"][skn[0]].loc[lambda d: ~d.Flag_Gugur].head(10)[kunci])
    irisan = {s: len(t_base & set(S["hasil"][s].loc[lambda d: ~d.Flag_Gugur].head(10)[kunci])) for s in skn[1:]}
    r12, r13, r23 = sp[0, 1], sp[0, 2], sp[1, 2]
    terbesar = bk.mean(axis=1).idxmax()
    dok.p(f"**Interpretasi.** ρ(S1,S2) = **{r12:.3f}** ({E.interpretasi_spearman(r12)}); ρ(S1,S3) = **{r13:.3f}** ({E.interpretasi_spearman(r13)}); ρ(S2,S3) = **{r23:.3f}**. "
          f"Skenario yang paling mengubah urutan terhadap baseline adalah **{'S2 (afirmasi ekonomi)' if r12 < r13 else 'S3 (afirmasi wilayah)'}**. "
          f"Irisan Top-10 terhadap baseline: S2 = {irisan[skn[1]]}/10, S3 = {irisan[skn[2]]}/10. Pergeseran rata-rata terbesar terjadi pada kelompok peringkat **{terbesar}** "
          f"({bk.mean(axis=1).max():.1f} posisi). Model dinilai **{E.interpretasi_spearman(rho_min)}** secara global karena perubahan bobot satu kriteria hanya mengubah satu dimensi "
          "yang kemudian diredam oleh basis aturan Mamdani. Konsekuensi praktis: kandidat yang berada di sekitar batas kuota harus dilengkapi verifikasi lapangan.")

    dok.h2("5.2 Komparasi lintas metode: FDSS vs SAW klasik (D.2)")
    dok.p("SAW dihitung pada data yang sama: r_ij = poin_ij / max_j, w_j = max_j / Σ max, sehingga V_i = Skor_Pakar_i / SKOR_MAX (linier, tanpa fungsi keanggotaan).")
    t = K["tabel"]
    f10 = t.head(10)[[kunci, "Peringkat_FDSS", "Indeks_Fuzzy", "Peringkat_SAW", "Skor_SAW"]]
    s10 = t.sort_values("Peringkat_SAW").head(10)[[kunci, "Peringkat_SAW", "Skor_SAW", "Peringkat_FDSS", "Indeks_Fuzzy"]]
    dok.tabel(f10, "Tabel 26. Top-10 FDSS beserta peringkatnya menurut SAW", [3.5, 2, 2, 2, 2])
    dok.tabel(s10, "Tabel 27. Top-10 SAW beserta peringkatnya menurut FDSS", [3.5, 2, 2, 2, 2])
    dok.gambar(fig_saw(K, folder), "Gambar 9. Perbandingan peringkat FDSS dan SAW", 16.5)
    dok.p(f"Korelasi Spearman FDSS–SAW seluruh kandidat lolos = **{K['rho']:.3f}**; irisan Top-10 = **{K['irisan_top']}/10**. "
          f"Terdapat **{len(K['reversal'])} kandidat** yang peringkatnya bergeser ≥ 2 posisi (rank reversal).")
    rv = rev[[kunci, "Rank_FDSS", "Rank_SAW", "Selisih", "Dim_C1", "Dim_C2", "Dim_C3", "Dim_C4", "Skor_Pakar"]].copy()
    dok.tabel(rv, "Tabel 28. Kandidat rank reversal pada zona atas (selisih = peringkat SAW − peringkat FDSS; positif = dinaikkan FDSS)", None, kecil=True)
    bs_ = E.hitung_batas_skor(cfg)
    for _, rr in rev.head(3).iterrows():
        dims = {d: float(rr[f"Dim_{d}"]) for d in ["C1", "C2", "C3", "C4"]}
        kuat, lemah = max(dims, key=dims.get), min(dims, key=dims.get)
        pangsa = bs_["dimensi"][kuat][1] / bs_["skor_max"]
        bobot = cfg["dimensi"][kuat]["bobot"]
        arah = "dinaikkan" if rr["Selisih"] > 0 else "diturunkan"
        if rr["Selisih"] < 0:
            alasan = (f"SAW menjumlahkan poin secara linier, dan dimensi {kuat} menyumbang {pangsa:.0%} dari poin maksimum sehingga menutupi kelemahan di {lemah} "
                      f"(kompensasi penuh). FDSS membatasi pengaruh {kuat} pada bobot dimensi {bobot:.0%} serta mensyaratkan beberapa dimensi tinggi sekaligus melalui aturan IF–THEN, "
                      f"sehingga indeks lebih rendah. Keputusan FDSS lebih adil karena kekuatan administrasi tidak otomatis menggantikan kerentanan hunian/ekonomi yang rendah.")
        else:
            alasan = (f"profil kerentanannya relatif merata (dimensi terlemah {lemah} = {dims[lemah]:.2f}), sehingga banyak aturan berkonsekuen tinggi aktif sekaligus; SAW menahan kandidat ini "
                      f"karena total poinnya biasa saja. FDSS lebih adil karena tidak terlalu menghukum kandidat yang kerentanannya tersebar di beberapa dimensi.")
        dok.p(f"**{rr[kunci]}** — peringkat SAW {int(rr['Rank_SAW'])} → FDSS {int(rr['Rank_FDSS'])} ({arah} {abs(int(rr['Selisih']))} posisi). "
              f"Dimensi: C1={dims['C1']:.2f}, C2={dims['C2']:.2f}, C3={dims['C3']:.2f}, C4={dims['C4']:.2f}. Analisis: {alasan}")
    tb = K["tabel"].copy()
    tb["Min_Dim"] = tb[["Dim_C1", "Dim_C2", "Dim_C3", "Dim_C4"]].min(axis=1)
    grp = tb.assign(Kelompok=np.select([tb["Selisih"] >= 2, tb["Selisih"] <= -2], ["Dinaikkan FDSS (Δ ≥ 2)", "Diturunkan FDSS (Δ ≤ −2)"], "Stabil (|Δ| < 2)")).groupby("Kelompok")[
        ["Dim_C1", "Dim_C2", "Dim_C3", "Dim_C4", "Min_Dim"]].mean().round(3).reset_index()
    grp.insert(1, "n", tb.assign(Kelompok=np.select([tb["Selisih"] >= 2, tb["Selisih"] <= -2], ["Dinaikkan FDSS (Δ ≥ 2)", "Diturunkan FDSS (Δ ≤ −2)"], "Stabil (|Δ| < 2)")).groupby("Kelompok").size().reindex(grp["Kelompok"]).values)
    dok.tabel(grp, "Tabel 29. Profil rata-rata dimensi menurut arah perubahan peringkat FDSS vs SAW", [4, 1, 1.5, 1.5, 1.5, 1.5, 1.8], kecil=True)
    naik, turun = grp.set_index("Kelompok")["Min_Dim"].get("Dinaikkan FDSS (Δ ≥ 2)", np.nan), grp.set_index("Kelompok")["Min_Dim"].get("Diturunkan FDSS (Δ ≤ −2)", np.nan)
    pangsa_c1 = bs_["dimensi"]["C1"][1] / bs_["skor_max"]
    dok.p(f"**Pola agregat.** Rata-rata dimensi terlemah kandidat yang dinaikkan FDSS = {naik:.3f} vs {turun:.3f} pada yang diturunkan. "
          + ("Kandidat yang dinaikkan memang memiliki profil lebih merata. " if naik > turun else
             "Pada data ini pola 'profil lebih merata' tidak dominan; perbedaan lebih ditentukan oleh bobot dimensi. ")
          + f"Dimensi C1 (administrasi) menyerap {pangsa_c1:.0%} dari poin maksimum dalam SAW tetapi hanya {cfg['dimensi']['C1']['bobot']:.0%} bobot dimensi dalam FDSS; "
          "inilah sumber utama rank reversal. Istilah 'lebih adil' di sini berarti pengaruh tiap dimensi mengikuti bobot kebijakan yang eksplisit, bukan jumlah poin yang kebetulan; "
          "kewajaran bobot tersebut tetap perlu divalidasi pakar.")

    dok.h2("5.3 Dokumen rekomendasi akhir untuk pimpinan (D.3)")
    dok.tabel(pd.DataFrame([
        ["Kuota inti (SANGAT LAYAK di ketiga skenario)", ctx["kuota"], f"≈ {ctx['kuota'] / n_lolos:.0%} dari kandidat lolos administrasi"],
        ["Daftar perluasan (Layak ke atas di ketiga skenario)", len(ctx["perluasan"]), f"kuota maksimum {ctx['kuota_maks']} bila anggaran tersedia"],
        ["Zona abu-abu DIPERTIMBANGKAN → wajib visitasi", ctx["n_abu"], f"prioritas tinggi: {ctx['prio1']} dekat batas Layak, {ctx['prio2']} data tidak lengkap, {ctx['instabil']} berubah kategori antar-skenario"],
    ], columns=["Dasar rekomendasi", "Jumlah", "Keterangan"]), "Tabel 30. Dasar kuantitatif rekomendasi", [6, 1.5, 6.5], kecil=True)
    for par in _md_para(ctx["ringkasan"]):
        dok.p(par)

    # ---------- Penutup ----------
    dok.h1("6. Kesimpulan, Keterbatasan & Saran")
    dok.ul([
        "Empat celah baseline tertutup: batas skor dinamis, cleaning otomatis, fuzzy sejati dengan Centroid, serta pemeringkatan tie-breaking dengan sinkronisasi DB.",
        f"Model FDSS stabil terhadap perubahan bobot (ρ {rho_min:.3f}–{rho_max:.3f}) namun berbeda dari SAW (ρ {K['rho']:.3f}); perbedaan bersumber dari bobot dimensi dan aturan non-linier.",
        "Web empat portal memenuhi seluruh butir Bagian C, termasuk What-If, auto-backup, Batch Re-Evaluation, dan SK.",
    ])
    dok.h3("Keterbatasan")
    dok.ul([
        "Data adalah simulasi; angka tidak boleh dipakai sebagai keputusan nyata sebelum dikalibrasi dengan data pendaftar riil.",
        "Bentuk kurva keanggotaan dan bobot dimensi adalah asumsi pakar; perlu validasi (AHP/Delphi) dan uji dengan keputusan panitia sebelumnya.",
        "Penentuan tingkat tiap kriteria masih tegas; penghalusan di level kriteria belum dilakukan.",
        "Spearman ρ menilai kestabilan urutan, bukan ketepatan keputusan terhadap kebutuhan nyata mahasiswa.",
        "Penyimpanan Streamlit Cloud sementara; akun demo harus diganti sebelum dipakai publik.",
    ])
    dok.h3("Saran pengembangan")
    dok.ul(["MF atas penghasilan numerik (rupiah) dan jarak kontinu; kalibrasi bobot dimensi dengan AHP.", "Uji beban dan pemindaian keamanan sebelum produksi.",
            "Integrasi DTSEN resmi melalui API serta penyimpanan database terkelola (mis. PostgreSQL) untuk produksi."])
    dok.h1("Lampiran — Struktur repositori & cara menjalankan")
    dok.p("`app.py`, `fdss_engine.py`, `rules_config.json`, `requirements.txt`, `laporan_uas.py`, folder `05_SISTEM_UPDATE_AMAN/backup_otomatis/`, `.streamlit/config.toml`, "
          "notebook `UAS_Capstone_FDSS_KIP_Unived_[NIM]_[Nama].ipynb`, dan laporan ini. Jalankan lokal: `pip install -r requirements.txt` lalu `streamlit run app.py`. "
          "Laporan ini dibuat otomatis oleh sel terakhir notebook (`bangun_laporan`) sehingga seluruh angka konsisten dengan hasil eksekusi.")

    # ---------- Render ----------
    judul = "Laporan Evaluasi & Rekomendasi UAS — SPK KIP-Kuliah Universitas Lembah Dempo (FDSS)"
    tgl = datetime.date.today().strftime("%d-%m-%Y")
    ident = {"Mahasiswa": f"{NAMA.replace('_', ' ')}", "NIM": NIM, "Mata kuliah": "Sistem Pendukung Keputusan (MPP215205) • 3 SKS",
             "Dosen pengampu": "Idi Hermansyah, S.Kom., M.Kom", "Tanggal laporan": tgl, "Repositori": ctx.get("url_repo", "SPK-FDSS-KIP-UNIVED (GitHub)"),
             "Aplikasi web": ctx.get("url_streamlit", "Streamlit Community Cloud")}
    os.makedirs(out_dir, exist_ok=True)
    md_path = os.path.join(out_dir, "Laporan_Evaluasi_Rekomendasi_UAS.md")
    pdf_path = os.path.join(out_dir, "Laporan_Evaluasi_Rekomendasi_UAS.pdf")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_md(dok, judul, "  \n".join(f"**{k}:** {v}" for k, v in ident.items())))
    render_pdf(dok, pdf_path, judul, ident, f"Laporan UAS SPK • {NAMA.replace('_', ' ')} ({NIM})")
    return {"pdf": pdf_path, "md": md_path, "gambar": folder, "uji": uji_otomatis(ctx)}
