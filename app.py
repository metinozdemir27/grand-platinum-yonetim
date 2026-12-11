import streamlit as st
import json, os, copy
from datetime import datetime

st.set_page_config(page_title="Grand Platinum Sitesi Yönetim & Aidat", page_icon="🏢", layout="wide")
VERI_DOSYASI = "bulut_verileri.json"
YONETICI_SIFRESI = "1234"
AYLAR = ["OCAK","ŞUBAT","MART","NİSAN","MAYIS","HAZİRAN","TEMMUZ","AĞUSTOS","EYLÜL","EKİM","KASIM","ARALIK"]
GIDER_KAT = ["Elektrik","Su","Doğalgaz","Asansör Bakım","Temizlik","Bahçe","Personel","Tamirat","Kırtasiye","Diğer Gider"]
GELIR_KAT = ["Geçmiş Kasa Devri","Ek Demirbaş / Yakıt","Ortak Alan Geliri","Diğer Gelir"]

def t_buyuk(m): return str(m).replace("i","İ").replace("ı","I").upper()
def tl(s): return f"{int(s):,} TL".replace(",",".")
def sonraki_ay(d):
    p = t_buyuk(d).strip().split()
    if p and p[0] in AYLAR:
        i = AYLAR.index(p[0])
        ni = (i + 1) % 12
        yil = int(p[1]) + (1 if ni == 0 else 0) if len(p) > 1 and p[1].isdigit() else ""
        return f"{AYLAR[ni]} {yil}".strip()
    return d

def veri_yukle():
    if os.path.exists(VERI_DOSYASI):
        try:
            with open(VERI_DOSYASI, "r", encoding="utf-8") as f:
                d = json.load(f)
                for k, v in [("site_adi","Grand Platinum"),("blok_adi","E Blok"),("yonetici_adi","E Blok Yönetimi"),("donem","ARALIK 2026"),("kayitlar",[]),("kasa",[]),("hareketler",[]),("arsiv",{}),("devir_yedek",None)]:
                    d.setdefault(k, v)
                return d
        except Exception: pass
    return {"site_adi":"Grand Platinum","blok_adi":"E Blok","yonetici_adi":"E Blok Yönetimi","donem":"ARALIK 2026","kayitlar":[{"daire":i,"ad":f"DAİRE {i} SAKİNİ","gecmis":0,"guncel":800,"durum":"Ev Sahibi","telefon":"","not":""} for i in range(1,49)],"kasa":[],"hareketler":[],"arsiv":{},"devir_yedek":None}

def veri_kaydet(v):
    v["kayitlar"].sort(key=lambda x: int(x["daire"]))
    with open(VERI_DOSYASI, "w", encoding="utf-8") as f: json.dump(v, f, ensure_ascii=False, indent=4)

def hareket_ekle(v, d, ad, isl, tut, acik):
    v["hareketler"].insert(0, {"tarih":datetime.now().strftime("%d.%m.%Y %H:%M"),"donem":v["donem"],"daire":d,"ad":ad,"islem":isl,"tutar":int(tut),"aciklama":acik})

veri = veri_yukle()
site, blok, donem, kayitlar, kasa = veri["site_adi"], veri["blok_adi"], veri["donem"], veri["kayitlar"], veri["kasa"]
st.title(f"🏢 {site} Sitesi - {blok}")
st.caption(f"Aktif Dönem: **{donem}** | Yönetim: **{veri['yonetici_adi']}**")

t_alacak = sum(int(k.get("gecmis",0))+int(k.get("guncel",0)) for k in kayitlar)
borclu_s = sum(1 for k in kayitlar if (int(k.get("gecmis",0))+int(k.get("guncel",0))) > 0)
t_gelir = sum(int(x.get("tutar",0)) for x in kasa if x.get("tip")=="GELİR")
t_gider = sum(int(x.get("tutar",0)) for x in kasa if x.get("tip")=="GİDER")
c1, c2, c3 = st.columns(3)
c1.metric("💰 Net Kasa", tl(t_gelir - t_gider))
c2.metric("📋 Toplam Alacak", tl(t_alacak), f"{borclu_s} Borçlu")
c3.metric("📊 Gelir / Gider", f"+{tl(t_gelir)}", f"-{tl(t_gider)}")
st.divider()

if "yetkili" not in st.session_state: st.session_state.yetkili = False
s1, s2, s3, s4 = st.tabs(["📋 Borç Listesi", "💼 Kasa", "📜 Arşiv", "🔐 Yönetici"])

with s1:
    ara = st.text_input("🔍 Daire No veya İsim Ara")
    flt = st.radio("Filtre:", ["Tümü","Borçlular","Temiz"], horizontal=True)
    for k in sorted(kayitlar, key=lambda x: int(x["daire"])):
        g, gn = int(k.get("gecmis",0)), int(k.get("guncel",0))
        top = g + gn
        if (flt=="Borçlular" and top==0) or (flt=="Temiz" and top>0): continue
        if ara and ara not in str(k["daire"]) and t_buyuk(ara) not in t_buyuk(k["ad"]): continue
        with st.container(border=True):
            a, b = st.columns([2,1])
            a.markdown(f"**{'🔴' if top>0 else '🟢'} Daire {k['daire']} — {k['ad']}**")
            a.caption(f"Geçmiş: {tl(g)} | {donem}: {tl(gn)}")
            b.markdown(f"### {tl(top)}")

with s2:
    kf = st.radio("Tür:", ["Tümü","GELİR","GİDER"], horizontal=True)
    for x in kasa:
        if kf != "Tümü" and x["tip"] != kf: continue
        with st.container(border=True):
            a, b = st.columns([3,1])
            a.markdown(f"**{'🟢' if x['tip']=='GELİR' else '🔴'} {x['kategori']}** ({x['donem']})")
            a.caption(f"{x['tarih']} — {x['aciklama']}")
            b.markdown(f"**{'+' if x['tip']=='GELİR' else '-'}{tl(x['tutar'])}**")

with s3:
    arsiv = veri.get("arsiv", {})
    if arsiv:
        sec_a = st.selectbox("Geçmiş Dönem:", list(arsiv.keys()))
        for ak in arsiv[sec_a].get("kayitlar", []):
            st.write(f"{'🔴' if ak['toplam']>0 else '🟢'} Daire {ak['daire']} ({ak['ad']}): **{tl(ak['toplam'])}**")
    st.divider()
    for h in veri.get("hareketler", [])[:30]:
        st.write(f"• {h['tarih']} | Daire {h['daire']} ({h['ad']}) — {h['islem']}: **{tl(h['tutar'])}**")
with s4:
    if not st.session_state.yetkili:
        aktif_sifre = veri.get("ozel_sifre", YONETICI_SIFRESI)
        pw = st.text_input("Yönetici Şifresi", type="password")
        if st.button("Giriş Yap", type="primary"):
            if pw == aktif_sifre: st.session_state.yetkili = True; st.rerun()
            else: st.error("Hatalı şifre!")
        with st.expander("🔑 Şifremi Unuttum (Kurtarma Kodu ile Sıfırla)"):
            puk = st.text_input("Kurtarma Kodunu Girin", type="password")
            y_pw = st.text_input("Yeni Yönetici Şifresi Belirleyin", type="password")
            if st.button("Şifreyi Sıfırla ve Giriş Yap"):
                if puk == "2026" and len(y_pw.strip()) >= 3:
                    veri["ozel_sifre"] = y_pw.strip()
                    veri_kaydet(veri)
                    st.session_state.yetkili = True
                    st.success("Yeni şifreniz kaydedildi!")
                    st.rerun()
                else:
                    st.error("Kurtarma kodu hatalı veya yeni şifre en az 3 karakter olmalı!")
    else:
        if st.button("Çıkış Yap"): st.session_state.yetkili = False; st.rerun()
        secim = st.selectbox("İşlem Seçin:", ["1. Aidat Tahsilatı Al","2. Daire Düzenle","3. Kasa Gelir/Gider Ekle-Sil","4. Yeni Aya Devret / Geri Al","5. Borç Mesajı Hazırla","6. Ayarlar & Yedek"])
        if secim.startswith("1."):
            d_map = {f"Daire {k['daire']} - {k['ad']} ({tl(int(k['gecmis'])+int(k['guncel']))})": k["daire"] for k in kayitlar}
            d_no = d_map[st.selectbox("Daire:", list(d_map.keys()))]
            ak = next(k for k in kayitlar if k["daire"]==d_no)
            borc = int(ak["gecmis"]) + int(ak["guncel"])
            od = st.number_input("Tahsilat (TL)", min_value=1, value=max(1, borc), step=50)
            if st.button("Ödemeyi Al & Kasaya İşle", type="primary"):
                kal = min(od, borc)
                if kal >= int(ak["gecmis"]): kal -= int(ak["gecmis"]); ak["gecmis"]=0; ak["guncel"]=max(0, int(ak["guncel"])-kal)
                else: ak["gecmis"] = int(ak["gecmis"]) - kal
                hareket_ekle(veri, d_no, ak["ad"], "Aidat Tahsilatı", od, "Mobil Tahsilat")
                kasa.insert(0, {"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"tarih":datetime.now().strftime("%d.%m.%Y %H:%M"),"donem":donem,"tip":"GELİR","kategori":"Aidat Tahsilatı","tutar":int(od),"aciklama":f"Daire {d_no} - {ak['ad']}"})
                veri_kaydet(veri); st.success("Ödeme işlendi!"); st.rerun()
        elif secim.startswith("2."):
            d_map = {f"Daire {k['daire']} - {k['ad']}": k["daire"] for k in kayitlar}
            k = next(x for x in kayitlar if x["daire"]==d_map[st.selectbox("Daire:", list(d_map.keys()))])
            yad = st.text_input("Ad Soyad", value=k["ad"])
            yg = st.number_input("Geçmiş Borç", min_value=0, value=int(k["gecmis"]), step=50)
            ygn = st.number_input("Dönem Aidatı", min_value=0, value=int(k["guncel"]), step=50)
            ydur = st.selectbox("Durum", ["Ev Sahibi","Kiracı","Boş Daire"])
            ytel = st.text_input("Telefon", value=k.get("telefon",""))
            ynot = st.text_input("Not / Plaka", value=k.get("not",""))
            if st.button("Kaydet", type="primary"):
                k.update({"ad":t_buyuk(yad),"gecmis":int(yg),"guncel":int(ygn),"durum":ydur,"telefon":ytel,"not":ynot})
                veri_kaydet(veri); st.success("Güncellendi!"); st.rerun()
        elif secim.startswith("3."):
            tip = st.radio("Tür", ["GİDER","GELİR"], horizontal=True)
            kat = st.selectbox("Kategori", GIDER_KAT if tip=="GİDER" else GELIR_KAT)
            tut = st.number_input("Tutar (TL)", min_value=1, value=500, step=50)
            ack = st.text_input("Açıklama")
            if st.button("Kasaya Ekle", type="primary"):
                kasa.insert(0, {"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"tarih":datetime.now().strftime("%d.%m.%Y %H:%M"),"donem":donem,"tip":tip,"kategori":kat,"tutar":int(tut),"aciklama":ack or "-"})
                veri_kaydet(veri); st.success("Eklendi!"); st.rerun()
            if kasa:
                s_map = {f"{x['tarih']} | {x['kategori']} ({tl(x['tutar'])})": x["id"] for x in kasa}
                sid = s_map[st.selectbox("Silinecek Kayıt:", list(s_map.keys()))]
                if st.button("Kaydı Sil"): veri["kasa"]=[x for x in kasa if x["id"]!=sid]; veri_kaydet(veri); st.rerun()
        elif secim.startswith("4."):
            y_ay = sonraki_ay(donem)
            ya = st.number_input("Yeni Aidat (TL)", min_value=0, value=800, step=50)
            if st.button(f"'{y_ay}' Dönemine Devret", type="primary"):
                veri["devir_yedek"] = {"onceki_donem":donem,"onceki_veriler":copy.deepcopy(kayitlar)}
                veri["arsiv"][donem] = {"kapanis_tarihi":datetime.now().strftime("%d.%m.%Y"),"kayitlar":[{"daire":x["daire"],"ad":x["ad"],"gecmis":x["gecmis"],"guncel":x["guncel"],"toplam":int(x["gecmis"])+int(x["guncel"])} for x in kayitlar]}
                for x in kayitlar: x["gecmis"]=int(x["gecmis"])+int(x["guncel"]); x["guncel"]=int(ya)
                veri["donem"]=y_ay; veri_kaydet(veri); st.rerun()
            if veri.get("devir_yedek") and st.button("Son Devri Geri Al"):
                yd = veri["devir_yedek"]; veri["kayitlar"]=yd["onceki_veriler"]; veri["donem"]=yd["onceki_donem"]; veri["devir_yedek"]=None; veri_kaydet(veri); st.rerun()
        elif secim.startswith("5."):
            d_map = {f"Daire {k['daire']} - {k['ad']}": k for k in kayitlar}
            k = d_map[st.selectbox("Daire:", list(d_map.keys()))]
            top = int(k["gecmis"])+int(k["guncel"])
            msg = f"Sayın {k['ad']}, {site} Sitesi {blok} Daire {k['daire']} {donem} dönemi toplam aidat borcunuz {tl(top)}'dir. Saygılarımızla, {veri['yonetici_adi']}" if top>0 else f"Sayın {k['ad']}, {site} Sitesi {blok} Daire {k['daire']} aidat ödemeniz alınmıştır, borcunuz 0 TL'dir. Teşekkür ederiz."
            st.code(msg, language=None)
        elif secim.startswith("6."):
            ys = st.text_input("Site Adı", value=site); yb = st.text_input("Blok", value=blok); yy = st.text_input("Yönetici", value=veri["yonetici_adi"])
            yn = st.number_input("Daire Sayısı", min_value=1, max_value=500, value=len(kayitlar))
            if st.button("Ayarları Kaydet"):
                veri.update({"site_adi":ys,"blok_adi":yb,"yonetici_adi":yy})
                mp = {int(x["daire"]):x for x in kayitlar}
                veri["kayitlar"] = [mp[i] if i in mp else {"daire":i,"ad":f"DAİRE {i} SAKİNİ","gecmis":0,"guncel":0} for i in range(1,int(yn)+1)]
                veri_kaydet(veri); st.rerun()
            if st.button("🗑️ Geçmiş Aylar Arşivini ve Hareketleri Temizle"):
                veri["arsiv"] = {}; veri["hareketler"] = []; veri["devir_yedek"] = None
                veri_kaydet(veri); st.warning("Arşiv ve hareket geçmişi temizlendi!"); st.rerun()
            if st.button("🗑️ Geçmiş Aylar Arşivini ve Hareketleri Temizle"):
                veri["arsiv"] = {}; veri["hareketler"] = []; veri["devir_yedek"] = None
                veri_kaydet(veri); st.warning("Arşiv ve hareket geçmişi temizlendi!"); st.rerun()
            ydk = json.dumps({"aidat_sistemi":veri,"kasa_sistemi":veri["kasa"]}, ensure_ascii=False, indent=4)
            st.download_button("📥 Yedek İndir (.json)", ydk, "MOBIL_YEDEK.json", "application/json")
            up = st.file_uploader("Yedek Yükle (.json)", type=["json"])
            if up and st.button("Yedeği Aktar"):
                pk = json.load(up)
                if "aidat_sistemi" in pk:
                    a = pk["aidat_sistemi"]
                    for k_ad in ("site_adi","blok_adi","yonetici_adi","donem","kayitlar","arsiv","hareketler"):
                        if k_ad in a: veri[k_ad] = a[k_ad]
                    veri["kasa"] = pk.get("kasa_sistemi", [])
                    veri_kaydet(veri); st.success("Yüklendi!"); st.rerun()