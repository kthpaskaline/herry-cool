from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Dasbor Herry Cool", page_icon="❄️", layout="wide")
D = Path(__file__).parent / "data"
BIRU, ABU = "#1F5C99", "#C9CED6"
WARNA = alt.Scale(domain=["Normal", "Rendah", "Habis"], range=[ABU, "#8FB8DE", BIRU])
BULAT = alt.Axis(tickMinStep=1, format="d")   # sumbu jumlah: hanya bilangan bulat

def tampil(ch):
    """Kurangi tinta non-data: tanpa garis grid dan bingkai."""
    st.altair_chart(ch.configure_axis(grid=False).configure_view(strokeWidth=0), width="stretch")
WAJIB = ["id_produk", "nama_produk", "jenis_produk", "merek", "kemasan", "satuan_harga", "harga_jual_rp",
         "stok", "status_stok", "isi_bersih", "satuan_isi", "harga_per_satuan_rp", "jumlah_fakta"]
SENSITIF = {"harga_beli", "nilai_stok", "barcode", "deskripsi"}
MEREK = {"Refrigerant": "Tanpa merek (generik)", "Tidak diketahui": "Merek tidak diketahui"}

def baca(src):
    df = pd.read_csv(src)
    df.columns = df.columns.str.strip()
    bocor = SENSITIF & {c.lower().replace(" ", "_") for c in df.columns}
    if bocor:
        raise ValueError(f"File berisi kolom sensitif ({', '.join(sorted(bocor))}). Hapus kolom itu lalu unggah ulang.")
    kurang = [c for c in WAJIB if c not in df.columns]
    if kurang:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(kurang)}. Gunakan format produk_final.csv.")
    if df.id_produk.duplicated().any():
        raise ValueError("id_produk ada yang kembar.")
    df.attrs["kolom_asli"] = list(df.columns)
    df["merek_tampil"] = df.merek.replace(MEREK)
    return df

@st.cache_data
def bawaan():
    return (baca(D / "produk_final.csv"), pd.read_csv(D / "pengganti_stok_habis.csv"),
            pd.read_csv(D / "cakupan_pembanding.csv"), len(pd.read_csv(D / "item_dikeluarkan.csv")))

df, pasangan, cakupan, n_luar = bawaan()

st.sidebar.header("Data")
up = st.sidebar.file_uploader("Perbarui data (CSV format produk_final)", type="csv")
if up:
    try:
        df = baca(up)
        st.sidebar.success(f"Data diperbarui: {len(df)} item")
    except Exception as e:
        st.sidebar.error(str(e))

st.sidebar.header("Filter")
jenis = st.sidebar.multiselect("Jenis produk", sorted(df.jenis_produk.unique()))
kem = st.sidebar.multiselect("Kemasan", sorted(df.kemasan.dropna().unique()))
mrk = st.sidebar.multiselect("Merek", sorted(df.merek_tampil.unique()))
sts = st.sidebar.multiselect("Status stok", ["Normal", "Rendah", "Habis"])
cari = st.sidebar.text_input("Cari nama produk")
f = df.copy()
for kol, pil in [("jenis_produk", jenis), ("kemasan", kem), ("merek_tampil", mrk), ("status_stok", sts)]:
    if pil: f = f[f[kol].isin(pil)]
if cari: f = f[f.nama_produk.str.contains(cari, case=False, na=False)]

st.title("Dasbor stok dan produk Herry Cool")
st.caption("Satu potret stok POS per 25 Oktober 2026. Tidak ada data penjualan, jadi tidak ada analisis produk terlaris atau prediksi permintaan.")
if f.empty:
    st.warning("Tidak ada item yang cocok dengan filter."); st.stop()

df["merek_tak_jelas"] = df.merek_tampil.isin(MEREK.values())
f = f.assign(merek_tak_jelas=f.merek_tampil.isin(MEREK.values()))
n_total = len(df) + n_luar
c = st.columns(6)
c[0].metric("Item dalam cakupan", f"{len(f)} dari {n_total}", help="Item lain di luar cakupan perbandingan")
c[1].metric("Jenis produk", f.jenis_produk.nunique())
for k, s_ in zip(c[2:5], ["Normal", "Rendah", "Habis"]):
    k.metric(f"Stok {s_.lower()}", int((f.status_stok == s_).sum()))
c[5].metric("Merek tidak jelas", f"{int(f.merek_tak_jelas.sum())} dari {len(f)}")

def batang(d, x, y, judul=None, warna=None, tip=None, urut="-x", bulat=False, xt=None, label=False):
    if judul: st.subheader(judul)
    enc = dict(y=alt.Y(y, title=None, sort=urut, axis=alt.Axis(labelLimit=260)),
               x=alt.X(x, title=xt, axis=BULAT if bulat else alt.Axis()))
    enc["color"] = warna if warna is not None else alt.value(BIRU)
    if tip: enc["tooltip"] = tip
    ch = alt.Chart(d).mark_bar().encode(**enc)
    if label:   # nilai 0 tidak tampak sebagai batang, jadi angkanya ditulis
        ch = ch + alt.Chart(d).mark_text(align="left", dx=4).encode(
            y=alt.Y(y, sort=urut), x=alt.X(x), text=alt.Text(x, format="~g"))
    tampil(ch)

t1, t2, t3, t4, t5, t6, t7 = st.tabs(["Ringkasan", "Stok (Q1)", "Pengganti (Q2)", "Harga (Q3)",
                                      "Merek (Q4)", "Pembanding (Q5)", "Kelengkapan data (Q6)"])

with t1:
    mode = st.radio("Kelompokkan per", ["Jenis dan kemasan", "Jenis produk"], horizontal=True,
                    help="Kemasan (Can, Ecer, Kaleng) menentukan ukuran isi dan harga per kg, jadi sebaiknya tidak digabung.")
    ket_item = (f.nama_produk + " (stok " + f.stok.map(lambda v: f"{v:g}".replace(".", ",")) + " "
                + f.satuan_harga.fillna("").str.replace("per ", "", regex=False) + ")")
    g = f.assign(ket_item=ket_item, kelompok=f.jenis_produk if mode == "Jenis produk" else
                 f.jenis_produk + f.kemasan.apply(lambda k: "" if k in ("Tidak berlaku", None) or pd.isna(k) else " · " + k))
    r = (g.groupby(["kelompok", "status_stok"], as_index=False)
         .agg(jumlah_item=("id_produk", "size"), item=("ket_item", lambda x: "; ".join(x))))
    r["urut"] = r.status_stok.map({"Habis": 0, "Rendah": 1, "Normal": 2})
    r = r.sort_values(["kelompok", "urut"])
    st.subheader("Jumlah item per " + ("jenis dan kemasan" if mode != "Jenis produk" else "jenis") + " dan status stok")
    base = alt.Chart(r).encode(y=alt.Y("kelompok:N", title=None, sort="-x", axis=alt.Axis(labelLimit=260)))
    bar = base.mark_bar().encode(x=alt.X("jumlah_item:Q", title="Jumlah item (produk), bukan jumlah stok", axis=BULAT), order=alt.Order("urut:Q"),
                                 color=alt.Color("status_stok:N", scale=WARNA, title="Status"),
                                 tooltip=[alt.Tooltip("kelompok:N", title="Kelompok"), alt.Tooltip("status_stok:N", title="Status stok"),
                                          alt.Tooltip("jumlah_item:Q", title="Jumlah item"), alt.Tooltip("item:N", title="Item dan stok")])
    tampil(bar.properties(height=max(200, 28 * r.kelompok.nunique())))
    ukuran = (f[f.kemasan.isin(["Can", "Ecer", "Kaleng"])].groupby("kemasan")
              .agg(lo=("isi_bersih", "min"), hi=("isi_bersih", "max"), sat=("satuan_isi", "first"),
                   harga=("satuan_harga", lambda x: "/".join(sorted({v.replace("per ", "") for v in x})))))
    fmt = lambda v: f"{v:g}".replace(".", ",")
    ket = "; ".join(f"**{k}**: {fmt(r_.lo)}" + (f" sampai {fmt(r_.hi)}" if r_.hi != r_.lo else "") + f" {r_.sat} per kemasan (dijual per {r_.harga})"
                    for k, r_ in ukuran.iterrows())
    st.caption("Isi per kemasan: " + ket + ". Satuan stok berbeda antar kemasan, jadi jumlah item (bukan jumlah stok) yang dihitung. "
               "Item Habis dimulai dari garis dasar yang sama. Arahkan kursor ke batang untuk melihat nama item dan stok sebenarnya.")
    rk = (f.groupby("jenis_produk").agg(item=("id_produk", "size"),
          habis=("status_stok", lambda x: (x == "Habis").sum()), rendah=("status_stok", lambda x: (x == "Rendah").sum()),
          merek_tidak_jelas=("merek_tak_jelas", "sum"), rata_fakta=("jumlah_fakta", "mean")).round(1)
          .join(cakupan.set_index("nama_produk").jumlah_merek_pembanding).reset_index())
    st.subheader("Ringkasan per jenis")
    st.dataframe(rk.sort_values("habis", ascending=False), hide_index=True, width="stretch")

with t2:
    st.subheader("Stok per item")
    sat = st.selectbox("Satuan stok", sorted(f.satuan_harga.dropna().unique()),
                       help="Satuan berbeda (kg, can, kaleng, tabung, meter) tidak dibandingkan pada satu sumbu.")
    ds = f[f.satuan_harga == sat]
    batang(ds, "stok:Q", "nama_produk:N", warna=alt.Color("status_stok:N", scale=WARNA, title="Status"),
           tip=["nama_produk", "kemasan", "satuan_harga", "stok", "status_stok"],
           bulat=bool((ds.stok % 1 == 0).all()), xt=f"Stok ({sat.replace('per ', '')})", label=True)
    st.caption("Stok hanya dibandingkan pada satuan yang sama. Pilih satuan lain untuk melihat item lainnya.")
    k = (f.assign(habis=f.status_stok.eq("Habis")).groupby("kemasan", as_index=False)
         .agg(item=("id_produk", "size"), habis=("habis", "sum")))
    k["persen_habis"] = (k.habis / k.item * 100).round(0)
    st.subheader("Item habis per kemasan")
    st.dataframe(k.sort_values("persen_habis", ascending=False), hide_index=True, width="stretch")
    st.caption("Jumlah item per kemasan sangat kecil, jadi ini pola pada data ini, bukan kesimpulan statistik.")

with t3:
    habis = f[f.status_stok == "Habis"]
    if habis.empty:
        st.success("Tidak ada item habis pada filter ini.")
    else:
        nama = df.set_index("id_produk").nama_produk
        pid = st.selectbox("Item stok habis", habis.id_produk, format_func=lambda i: nama[i])
        asal = df.set_index("id_produk").loc[pid]
        p = pasangan[pasangan.id_habis == pid][["id_pengganti"]].merge(df, left_on="id_pengganti", right_on="id_produk")
        if p.empty:
            st.warning("Belum ada pengganti sejenis.")
        else:
            pakai = pasangan.groupby("id_pengganti").id_habis.nunique()
            p["selisih_harga_per_satuan_%"] = ((p.harga_per_satuan_rp / asal.harga_per_satuan_rp - 1) * 100).round(1)
            p["dipakai_oleh_n_item_habis"] = p.id_pengganti.map(pakai)
            p = p.assign(_u=p.status_stok.map({"Normal": 0, "Rendah": 1})).sort_values(["_u", "harga_per_satuan_rp"])
            st.write(f"**{len(p)} pengganti** untuk {asal.nama_produk}")
            if (p.status_stok == "Rendah").any():
                st.warning("Ada pengganti berstok rendah. Cek stok fisik sebelum menawarkan.")
            st.dataframe(p[["nama_produk", "kemasan", "stok", "status_stok", "harga_jual_rp", "harga_per_satuan_rp",
                            "selisih_harga_per_satuan_%", "dipakai_oleh_n_item_habis"]], hide_index=True, width="stretch")
            st.caption("Harga per satuan kemasan Can lebih rendah daripada Ecer; itu bukan perbedaan mutu. "
                       "Kolom terakhir: berapa item habis yang memakai pengganti yang sama.")

with t4:
    fr = df[df.jenis_produk.str.startswith("Freon")].copy()
    fr["median_jenis"] = fr.groupby("jenis_produk").harga_per_satuan_rp.transform("median")
    fr["deviasi_%"] = ((fr.harga_per_satuan_rp / fr.median_jenis - 1) * 100).round(1)
    fr["menyimpang_30"] = fr["deviasi_%"].abs() > 30
    fr = fr[fr.id_produk.isin(f.id_produk)]
    if fr.empty:
        st.info("Tidak ada item freon pada filter ini. Harga per kg dibandingkan hanya untuk freon.")
    else:
        st.subheader("Harga per kg freon")
        batang(fr, "harga_per_satuan_rp:Q", "nama_produk:N",
               warna=alt.condition("datum.menyimpang_30", alt.value(BIRU), alt.value(ABU)),
               tip=["nama_produk", "kemasan", "harga_jual_rp", "harga_per_satuan_rp", "deviasi_%"],
               xt="Harga per kg (Rp)")
        st.caption("Biru: menyimpang lebih dari 30% dari median jenisnya. Selisih ini mencerminkan ukuran dan harga kemasan, bukan mutu.")
        st.dataframe(fr.sort_values("deviasi_%")[["nama_produk", "kemasan", "merek_tampil", "harga_per_satuan_rp",
                     "median_jenis", "deviasi_%"]], hide_index=True, width="stretch")

with t5:
    st.subheader("Merek tidak tercatat jelas per jenis")
    mj = f.groupby("jenis_produk", as_index=False).agg(item=("id_produk", "size"), tidak_jelas=("merek_tak_jelas", "sum"))
    batang(mj, "tidak_jelas:Q", "jenis_produk:N", tip=["jenis_produk", "item", "tidak_jelas"], bulat=True, xt="Jumlah item")
    st.dataframe(f[f.merek_tak_jelas][["id_produk", "nama_produk", "merek_tampil"]], hide_index=True, width="stretch")
    st.caption("Tanpa merek (generik) berarti merek tidak tertulis di nama POS, bukan dipastikan tidak ada merek. "
               "Item ini perlu dikonfirmasi ke pemilik.")

with t6:
    q = cakupan.assign(rasio=(cakupan.jumlah_merek_pembanding / cakupan.jumlah_item_toko).round(2))
    a_, b_ = st.columns(2)
    with a_:
        st.subheader("Item toko dan merek pembanding")
        gp = (q.groupby(["jumlah_item_toko", "jumlah_merek_pembanding"], as_index=False)
              .agg(jenis=("nama_produk", lambda x: " dan ".join(v.replace("Freon ", "") for v in x))))
        base = alt.Chart(gp).encode(x=alt.X("jumlah_item_toko:Q", title="Jumlah item toko", axis=BULAT, scale=alt.Scale(zero=True)),
                                    y=alt.Y("jumlah_merek_pembanding:Q", title="Jumlah merek pembanding", axis=BULAT, scale=alt.Scale(zero=True)))
        xmax = gp.jumlah_item_toko.max()
        gp["sisi"] = gp.jumlah_item_toko.apply(lambda v: "kiri" if v == xmax else ("tengah" if v <= xmax / 2 else "kanan"))
        base = base.properties(height=300)
        teks = lambda al, dx, dy, nm: (base.transform_filter(alt.datum.sisi == nm)
                                       .mark_text(dx=dx, dy=dy, align=al, fontSize=11).encode(text="jenis"))
        tampil(base.mark_circle(size=120, color=BIRU).encode(tooltip=["jenis", "jumlah_item_toko", "jumlah_merek_pembanding"])
               + teks("right", -8, -10, "kiri") + teks("center", 0, -14, "tengah") + teks("left", 8, 16, "kanan"))
    with b_:
        st.subheader("Merek pembanding per item toko")
        batang(q, "rasio:Q", "nama_produk:N", warna=alt.condition("datum.rasio < 0.7", alt.value(BIRU), alt.value(ABU)),
               urut="x", tip=["nama_produk", "jumlah_item_toko", "jumlah_merek_pembanding", "rasio"],
               xt="Merek pembanding per item toko")
    r_ = q.jumlah_item_toko.corr(q.jumlah_merek_pembanding)
    st.caption(f"Korelasi {r_:.2f} pada {len(q)} jenis: pola, bukan kesimpulan statistik. "
               "Biru: rasio di bawah 0,7 (Freon R11 dan R22). Label R11, R22, R32, R134a, dan R404a adalah jenis Freon. Freon R11 hanya punya satu merek pembanding.")
    st.dataframe(q[["nama_produk", "jumlah_item_toko", "jumlah_merek_pembanding", "rasio", "merek_pembanding"]],
                 hide_index=True, width="stretch")

with t7:
    asli = df[df.attrs.get("kolom_asli", list(df.columns))]
    st.metric("Sel kosong pada data final", f"{int(asli.isna().sum().sum())} dari {asli.size}",
              help="Sel kosong tidak diisi dengan tebakan.")
    kosong_item = asli[["produsen", "negara_produsen"]].isna().sum(axis=1) if {"produsen", "negara_produsen"} <= set(asli.columns) else None
    a_, b_ = st.columns(2)
    with a_:
        if kosong_item is not None:
            st.subheader("Sel kosong per jenis")
            kj = df.assign(sel_kosong=kosong_item).groupby("jenis_produk", as_index=False).sel_kosong.sum()
            batang(kj, "sel_kosong:Q", "jenis_produk:N", tip=["jenis_produk", "sel_kosong"], bulat=True, xt="Jumlah sel kosong")
    with b_:
        st.subheader("Jumlah fakta bersumber per item")
        batang(f, "jumlah_fakta:Q", "nama_produk:N", warna=alt.condition("datum.jumlah_fakta <= 12", alt.value(BIRU), alt.value(ABU)),
               tip=["nama_produk", "jumlah_fakta"], bulat=True, xt="Jumlah fakta bersumber")
    st.caption("Biru: 12 fakta atau kurang. Untuk sel kosong, website menampilkan \"belum tersedia\" dan penjelasan AI dibatasi pada fakta yang ada.")
