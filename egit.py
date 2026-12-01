# -*- coding: utf-8 -*-
"""
Tüm eğitim burada. Saf Python (sklearn/numpy gerekmez).
Girdi : cevap.txt  (C = cevap cümlesi, N = niyet örneği), notlar/bilgi.json (öğrenilen bilgiler)
Çıktı : model.json (Naive Bayes niyet modeli + Markov cevap üretici)
Kullanım: python egit.py
"""
import json
import math
import os
import re
from collections import Counter, defaultdict

KLASOR = os.path.dirname(os.path.abspath(__file__))
BAS, SON = "<s>", "</s>"


def ogrenilen_bilgiler():
    yol = os.path.join(KLASOR, "notlar", "bilgi.json")
    if not os.path.exists(yol):
        return []
    with open(yol, encoding="utf-8") as f:
        return json.load(f).get("bilgiler", [])


def oku():
    cevaplar, niyet = defaultdict(list), []
    for b in ogrenilen_bilgiler():
        cevaplar["bilgi"].append(b)
    with open(os.path.join(KLASOR, "cevap.txt"), encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if not satir or satir.startswith("#") or "|" not in satir:
                continue
            tur, icerik = satir[0], satir[2:]
            sinif, metin = [p.strip() for p in icerik.split("|", 1)]
            if tur == "C":
                cevaplar[sinif].append(metin)
            elif tur == "N":
                niyet.append((metin, sinif))
    return dict(cevaplar), niyet


def ozellikler(metin):
    """Harf n-gram'ları (kelime sınırlı, 2-4), kelimeler ve kelime ikilileri."""
    kucuk = metin.lower()
    ozel = []
    for kelime in kucuk.split():
        p = " " + kelime + " "
        for n in (2, 3, 4):
            for i in range(len(p) - n + 1):
                ozel.append("c:" + p[i:i + n])
    kel = re.findall(r"\w+", kucuk)
    ozel += ["w:" + k for k in kel]
    ozel += ["b:" + a + " " + b for a, b in zip(kel, kel[1:])]
    return ozel


def niyet_egit(ornekler):
    sinif_say = Counter()
    ozellik_say = defaultdict(Counter)
    kelime_toplam = Counter()
    kume = set()
    for metin, sinif in ornekler:
        sinif_say[sinif] += 1
        for o in ozellikler(metin):
            ozellik_say[sinif][o] += 1
            kelime_toplam[sinif] += 1
            kume.add(o)
    return {
        "siniflar": sorted(sinif_say),
        "sinif_say": dict(sinif_say),
        "toplam_ornek": sum(sinif_say.values()),
        "ozellik_say": {s: dict(c) for s, c in ozellik_say.items()},
        "kelime_toplam": dict(kelime_toplam),
        "kume_boyut": len(kume),
    }


def markov_egit(cevaplar):
    model = {}
    for sinif, cumleler in cevaplar.items():
        n3, n2 = defaultdict(list), defaultdict(list)
        for c in cumleler:
            t = [BAS, BAS] + c.split() + [SON]
            for i in range(2, len(t)):
                n3[t[i - 2] + " " + t[i - 1]].append(t[i])
                n2[t[i - 1]].append(t[i])
        model[sinif] = {"n3": dict(n3), "n2": dict(n2),
                        "kopya": [c.lower() for c in cumleler]}
    return model


def kaydet():
    cevaplar, niyet = oku()
    paket = {
        "niyet": niyet_egit(niyet),
        "markov": markov_egit(cevaplar),
        "cevaplar": cevaplar,
    }
    with open(os.path.join(KLASOR, "model.json"), "w", encoding="utf-8") as f:
        json.dump(paket, f, ensure_ascii=False)
    return paket


if __name__ == "__main__":
    p = kaydet()
    print(f"niyet sınıfı: {len(p['niyet']['siniflar'])} | cevap sınıfı: {len(p['cevaplar'])} | "
          f"bilgi: {len(p['cevaplar'].get('bilgi', []))}")
