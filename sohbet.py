# -*- coding: utf-8 -*-
"""
Foxia sohbet botu.
Dosyalar: sohbet.py, egit.py, cevap.txt, model.json, test.py, notlar/
Kullanım: python sohbet.py
"""
import datetime
import difflib
import json
import math
import os
import random
import re

import egit

KLASOR = os.path.dirname(os.path.abspath(__file__))
MODEL_YOLU = os.path.join(KLASOR, "model.json")
NOT_KLASORU = os.path.join(KLASOR, "notlar")
NOTLAR_YOLU = os.path.join(NOT_KLASORU, "notlar.json")
BILGI_YOLU = os.path.join(NOT_KLASORU, "bilgi.json")

ESIK = 0.8                 # niyet olasılığı bu değerin altındaysa "belirsiz" say
NB_SICAKLIK = 0.05         # olasılıkları yumuşatır (Naive Bayes aşırı kesin olduğu için)
VARSAYILAN_BOT_AD = "Foxia"
BAS, SON = "<s>", "</s>"

if not os.path.exists(MODEL_YOLU):
    raise SystemExit("model.json bulunamadı. Önce: python egit.py")
with open(MODEL_YOLU, encoding="utf-8") as _f:
    PAKET = json.load(_f)
NIYET_MODELI = PAKET["niyet"]
MARKOV = PAKET["markov"]
CEVAPLAR = PAKET["cevaplar"]

GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
KONUSMA_NIYETLERI = {"selamlama", "nasilsin", "isim", "yapay_zeka", "yetenek", "hava", "onay", "tesekkur", "vedalasma", "uzgun", "mutlu", "stres", "saka", "oneri", "onay_nasilsin"}
KURAL_NIYETLERI = {"hesap", "saat", "not_kaydet", "not_goster",
                   "kullanici_ad_kaydet", "kullanici_ad_sor", "ad_degistir"}
SORU_KELIMELERI = {"nedir", "kimdir", "kim", "ne", "neresi", "hangi", "kaç", "kaçtır", "midir", "mı",
                   "mi", "mu", "mü", "nerede", "nasıl", "neden", "niçin", "kaçıncı"}
DURAK_KELIMELER = {"bir", "ve", "ile", "bu", "da", "de", "için", "olan", "en", "her", "ise", "çok"}
KISALTMALAR = {"slm": "selam", "sa": "selam", "mrb": "merhaba", "nbr": "nasılsın", "naber": "nasılsın",
               "tşk": "teşekkürler", "tsk": "teşekkürler", "tmm": "tamam", "saol": "sağol",
               "gorusuruz": "görüşürüz", "gunaydin": "günaydın", "tesekkurler": "teşekkürler",
               "tesekkur": "teşekkür", "nasilsin": "nasılsın", "kac": "kaç"}
ANAHTAR_KELIMELER = [
    "selam", "merhaba", "nasılsın", "nasıl", "iyiyim", "teşekkür", "teşekkürler", "sağol", "görüşürüz",
    "güle", "hoşça", "günaydın", "iyi", "akşam", "akşamlar", "sabah", "saat", "kaç", "tarih", "bugün",
    "çarpı", "bölü", "artı", "eksi", "adım", "adın", "ismin", "notlarımı", "göster", "mutlu", "üzgün",
    "stres", "şaka", "espri", "öneri", "öner", "film", "kitap", "yardım", "bilgi", "nedir", "kimdir",
    "yapay", "zeka", "robot", "hatırla", "mesaj", "yetenek", "neler", "yapabilirsin", "tamam", "peki",
    "olur", "anladım", "evet", "hayır", "hey", "selamlar", "hoş", "geldin",
]


# ---------- dosya yardımcıları ----------
def json_oku(yol, varsayilan):
    if not os.path.exists(yol):
        return varsayilan
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def json_yaz(yol, veri):
    os.makedirs(NOT_KLASORU, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


def bilgi_veri():
    return json_oku(BILGI_YOLU, {"bilgiler": [], "kullanici_ad": "", "bot_ad": VARSAYILAN_BOT_AD})


# ---------- metin işleme ----------
def yazim_duzelt(mesaj):
    yeni = []
    for k in mesaj.split():
        temiz = k.lower().strip("?!.,;:")
        if temiz in KISALTMALAR:
            yeni.append(KISALTMALAR[temiz])
            continue
        if len(temiz) >= 4 and temiz not in ANAHTAR_KELIMELER:
            eslesme = difflib.get_close_matches(temiz, ANAHTAR_KELIMELER, n=1, cutoff=0.75)
            if eslesme:
                yeni.append(eslesme[0])
                continue
        yeni.append(k)
    return " ".join(yeni)


def anahtar(metin):
    return {k for k in re.findall(r"\w+", metin.lower())
            if k not in SORU_KELIMELERI and k not in DURAK_KELIMELER}


def soru_var(mesaj):
    return any(k in SORU_KELIMELERI for k in re.findall(r"\w+", mesaj.lower()))


def yer_tutucu_doldur(metin):
    veri = bilgi_veri()
    simdi = datetime.datetime.now()
    gun = GUNLER[simdi.weekday()]
    degerler = {
        "{tarih_gün}": f"{simdi.strftime('%d.%m.%Y')}, {gun}",
        "{tarih}": simdi.strftime("%d.%m.%Y"),
        "{gün}": gun,
        "{saat}": simdi.strftime("%H:%M"),
        "{ad}": veri.get("kullanici_ad", ""),
        "{bot_ad}": veri.get("bot_ad", VARSAYILAN_BOT_AD),
    }
    for anahtar_metin, deger in degerler.items():
        metin = metin.replace(anahtar_metin, deger)
    return metin


# ---------- niyet ----------
def niyet_tahmin(mesaj):
    m = NIYET_MODELI
    V = m["kume_boyut"]
    ozel = egit.ozellikler(mesaj)
    n = max(1, len(ozel))
    skor = {}
    for s in m["siniflar"]:
        lp = math.log(m["sinif_say"][s] / m["toplam_ornek"])
        oz = m["ozellik_say"][s]
        toplam = m["kelime_toplam"][s]
        for o in ozel:
            lp += math.log((oz.get(o, 0) + 1) / (toplam + V))
        skor[s] = lp / n
    mx = max(skor.values())
    ex = {s: math.exp((v - mx) / NB_SICAKLIK) for s, v in skor.items()}
    z = sum(ex.values())
    b = max(ex, key=ex.get)
    return b, ex[b] / z


# ---------- cevap üretimi (Markov, yoksa hazır liste) ----------
def markov_uret(sinif, maks=18, deneme=60):
    d = MARKOV.get(sinif)
    if not d:
        return None
    for _ in range(deneme):
        t = [BAS, BAS]
        out = []
        while len(out) < maks:
            aday = d["n3"].get(t[-2] + " " + t[-1]) or d["n2"].get(t[-1])
            if not aday:
                break
            w = random.choice(aday)
            if w == SON:
                break
            t.append(w)
            out.append(w)
        if len(out) < 3:
            continue
        if any(out[i] == out[i + 1] == out[i + 2] for i in range(len(out) - 2)):
            continue
        metin = re.sub(r"\s+([,.!?])", r"\1", " ".join(out))
        if metin.lower() in d["kopya"]:
            continue
        return metin[:1].upper() + metin[1:] + ("" if metin[-1] in ".!?" else ".")
    return None


def cevap_uret(sinif):
    metin = markov_uret(sinif) or (random.choice(CEVAPLAR[sinif]) if CEVAPLAR.get(sinif) else "")
    metin = yer_tutucu_doldur(metin)
    metin = re.sub(r"\s+([,.!?])", r"\1", metin)      # boş yer tutucudan kalan boşlukları temizle
    return re.sub(r"\s{2,}", " ", metin).strip()


# ---------- kural tabanlı işler ----------
def hesapla(mesaj):
    m = mesaj.lower().replace("çarpı", "*").replace("bölü", "/").replace("artı", "+").replace("eksi", "-")
    r = re.search(r"(-?\d+(?:[.,]\d+)?)\s*([+\-*/])\s*(-?\d+(?:[.,]\d+)?)", m)
    if not r:
        return None
    a = float(r.group(1).replace(",", "."))
    b = float(r.group(3).replace(",", "."))
    op = r.group(2)
    if op == "/" and b == 0:
        return "Sıfıra bölme yapamam."
    s = {"+": a + b, "-": a - b, "*": a * b, "/": a / b}[op]
    s = int(s) if s == int(s) else round(s, 4)
    return f"Sonuç: {s}"


def saat_metni():
    simdi = datetime.datetime.now()
    return (f"Bugün {simdi.strftime('%d.%m.%Y')}, {GUNLER[simdi.weekday()]}. "
            f"Şu an saat {simdi.strftime('%H:%M')}.")


def not_ekle(mesaj):
    if ":" in mesaj:
        icerik = mesaj.split(":", 1)[1]
    else:
        icerik = re.sub(r"(?i)not al|bunu hatırla|şunu kaydet|şunu not et|not et|hatırla|kaydet|bunu not al",
                        "", mesaj)
    icerik = icerik.strip()
    if not icerik:
        return "Neyi not almamı istersin?"
    notlar = json_oku(NOTLAR_YOLU, [])
    notlar.append(icerik)
    json_yaz(NOTLAR_YOLU, notlar)
    return f"Tamam, not aldım: {icerik}"


def notlari_goster():
    notlar = json_oku(NOTLAR_YOLU, [])
    if not notlar:
        return "Kayıtlı notun yok."
    return "\n".join(f"{i}. {n}" for i, n in enumerate(notlar, 1))


def ad_kaydet(mesaj):
    r = (re.search(r"(?:adım|adim|ismim)\s+(\w+)", mesaj, re.I)
         or re.search(r"bana\s+(\w+)\s+(?:diye|de)", mesaj, re.I)
         or re.search(r"beni\s+(\w+)\s+diye", mesaj, re.I)
         or re.search(r"ben\s+(\w+)$", mesaj.strip(), re.I))
    if not r:
        return "Adını tam anlayamadım, bir daha yazar mısın?"
    ad = r.group(1).capitalize()
    veri = bilgi_veri()
    veri["kullanici_ad"] = ad
    json_yaz(BILGI_YOLU, veri)
    return f"Tamam, seni {ad} olarak hatırlayacağım."


def ad_sor():
    ad = bilgi_veri().get("kullanici_ad", "")
    return f"Adın {ad}." if ad else "Henüz adını bilmiyorum. Bana adını söyler misin?"


def bot_ad_degistir(mesaj):
    r = (re.search(r"(?:adın|ismin|adını|ismini)\s+(\w+)", mesaj, re.I)
         or re.search(r"sana\s+(\w+)\s+diye", mesaj, re.I))
    if not r or r.group(1).lower() in ("ne", "nedir"):
        return "Bana hangi adı vermek istersin?"
    yeni = r.group(1).capitalize()
    veri = bilgi_veri()
    veri["bot_ad"] = yeni
    json_yaz(BILGI_YOLU, veri)
    return f"Tamam, bundan sonra adım {yeni}."


def _eslesir(kelime, hedefler):
    if kelime in hedefler:
        return True
    return len(kelime) >= 4 and bool(difflib.get_close_matches(kelime, list(hedefler), n=1, cutoff=0.8))


def bilgi_ara(mesaj):
    bilgiler = bilgi_veri()["bilgiler"]
    sorgu = anahtar(mesaj)
    if not sorgu:
        return None
    en_iyi, en_skor = None, 0
    for cumle in bilgiler:
        hedef = anahtar(cumle)
        ortak = sum(1 for k in sorgu if _eslesir(k, hedef))
        if ortak > en_skor:
            en_iyi, en_skor = cumle, ortak
    if en_iyi and (en_skor >= 2 or en_skor / len(sorgu) >= 0.5):
        return en_iyi
    return None


def modeli_yenile():
    global PAKET, NIYET_MODELI, MARKOV, CEVAPLAR
    PAKET = egit.kaydet()
    NIYET_MODELI, MARKOV, CEVAPLAR = PAKET["niyet"], PAKET["markov"], PAKET["cevaplar"]


def bilgi_ekle(metin):
    if not metin:
        return "Kullanım: /ogret <bilgi cümlesi>"
    veri = bilgi_veri()
    veri["bilgiler"].append(metin)
    json_yaz(BILGI_YOLU, veri)
    modeli_yenile()
    return f"Kaydettim ve modele işledim: {metin}"


def hizli_egit():
    """cevap.txt ve notlar/bilgi.json'daki elle yapılan değişiklikleri hemen modele işler."""
    modeli_yenile()
    bilgi_sayisi = len(CEVAPLAR.get("bilgi", []))
    return f"Model yeniden eğitildi. Niyet sınıfı: {len(NIYET_MODELI['siniflar'])}, öğrenilen bilgi: {bilgi_sayisi}."


def bilgi_cevap(mesaj):
    """Bilgi tabanından konuyu bulur; Markov'dan konuyla ilgili bir cümle dener, yoksa bilgiyi verir."""
    fakt = bilgi_ara(mesaj)
    if not fakt:
        return None
    konu = anahtar(mesaj)
    for _ in range(10):
        uretilen = markov_uret("bilgi")
        if uretilen and konu & anahtar(uretilen):
            return uretilen
    return fakt


# ---------- ana cevap ----------
def kural_cevabi(niyet, mesaj):
    if niyet == "hesap":
        return hesapla(mesaj) or "Bir işlem yazar mısın? Örnek: 12 çarpı 3 kaç"
    if niyet == "saat":
        return saat_metni()
    if niyet == "not_kaydet":
        return not_ekle(mesaj)
    if niyet == "not_goster":
        return notlari_goster()
    if niyet == "kullanici_ad_kaydet":
        return ad_kaydet(mesaj)
    if niyet == "kullanici_ad_sor":
        return ad_sor()
    if niyet == "ad_degistir":
        return bot_ad_degistir(mesaj)
    return None


AD_KAYIT_DESEN = re.compile(r"(?:benim\s+)?(?:adım|adim|ismim|ismim)\s+(?!ne\b|neydi|nedir|ne\?)([^\s?!.,]+)", re.I)
AD_SORU_DESEN = re.compile(r"(?:adım|adim|ismim|ismimi|adımı|adimi)\s*(?:ne|neydi|nedir)|adımı\s+(?:biliyor|hatırl|unuttun)|ismimi\s+(?:biliyor|hatırl|unuttun)", re.I)


def ad_kural(mesaj):
    """Ad kaydı/sorgusunu model öncesi kurallarla yakalar. Eşleşme yoksa None."""
    if "?" not in mesaj and AD_SORU_DESEN.search(mesaj) is None and AD_KAYIT_DESEN.search(mesaj):
        return ad_kaydet(mesaj)
    if AD_SORU_DESEN.search(mesaj):
        return ad_sor()
    return None


def cevap_ver(mesaj):
    mesaj = yazim_duzelt(mesaj)
    kural = ad_kural(mesaj)
    if kural:
        return kural
    if re.search(r"\d", mesaj):
        h = hesapla(mesaj)
        if h:
            return h
    niyet, guven = niyet_tahmin(mesaj)
    if niyet == "isim" and not re.search(r"adın|ismin|isim|kimsin|hitap|diyeyim|adını|ismini|çağır", mesaj.lower()):
        niyet = "belirsiz"
    if niyet in KURAL_NIYETLERI:
        return kural_cevabi(niyet, mesaj)
    if soru_var(mesaj) or guven < ESIK or niyet == "belirsiz":
        b = bilgi_cevap(mesaj)
        if b:
            return b
        if soru_var(mesaj) and (niyet not in KONUSMA_NIYETLERI or guven < 0.6):
            return "Bunu bilmiyorum. İstersen /ogret ile bana öğretebilirsin."
    if guven < ESIK:
        return cevap_uret("belirsiz") or "Tam anlayamadım, başka türlü anlatır mısın?"
    return cevap_uret(niyet) or "Bu konuda şu an bir şey söyleyemiyorum."


YARDIM = """Komutlar:
  /yardim            Bu metin
  /ogret <bilgi>     Bilgi kaydeder (soru sorunca kullanılır)
  /ogret_hizli_egit  cevap.txt ve bilgi.json'daki elle yapılan değişiklikleri hemen modele işler
  çık                Çıkış
Yapabildiklerim: sohbet, hesap (12 çarpı 3 kaç), saat ve tarih, not al / notlarımı göster,
  adını kaydet / adım ne, bot adını değiştir (adın X olsun), bilgi soruları (Venüs nedir)."""


def yanit(mesaj):
    """Tek bir kullanıcı mesajına cevap üretir (komutlar dahil). Terminal ve Kivy arayüzü bunu kullanır."""
    mesaj = (mesaj or "").strip()
    if not mesaj:
        return None
    low = mesaj.lower()
    if low in ("/yardim", "/help"):
        return YARDIM
    if low == "/ogret_hizli_egit":
        return hizli_egit()
    if low.startswith("/ogret"):
        metin = mesaj[len("/ogret"):].strip()
        if AD_KAYIT_DESEN.search(metin):
            return ad_kaydet(metin)
        return bilgi_ekle(metin)
    if mesaj.startswith("/"):
        return f"Bilinmeyen komut: {mesaj.split()[0]}. Komutlar için /yardim yaz."
    return cevap_ver(mesaj)


def main():
    bot = bilgi_veri().get("bot_ad", VARSAYILAN_BOT_AD)
    print(f"Model yüklendi. Ben {bot}. Sohbete başlayabilirsin. Çıkmak için 'çık' yaz.\n")
    while True:
        mesaj = input("Sen: ").strip()
        if mesaj.lower() == "çık":
            print("Bot: Görüşmek üzere!")
            break
        cevap = yanit(mesaj)
        if cevap is not None:
            print("Bot: " + cevap + "\n")


if __name__ == "__main__":
    main()
