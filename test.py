# -*- coding: utf-8 -*-
"""
Foxia testleri. Kullanım: python test.py
Model (model.json) ve sohbet.py aynı klasörde olmalı.
"""
import os
import sys

KLASOR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KLASOR)
import sohbet  # noqa: E402

gecen = kalan = 0


def sonuc(ad, ok, detay=""):
    global gecen, kalan
    if ok:
        gecen += 1
        print(f"  [GEÇTİ] {ad} {detay}")
    else:
        kalan += 1
        print(f"  [KALDI] {ad} {detay}")


def main():
    print("Model")
    sonuc("niyet sınıfları yüklü", len(sohbet.NIYET_MODELI["siniflar"]) >= 20,
          f"({len(sohbet.NIYET_MODELI['siniflar'])} sınıf)")
    p = sohbet.niyet_tahmin("merhaba")
    sonuc("olasılık 0-1 aralığında", 0 <= p[1] <= 1)

    print("Yazım düzeltme")
    for girdi, beklenen in [("selan", "selamlama"), ("slm", "selamlama"), ("naber", "nasilsin"),
                            ("gorusuruz", "vedalasma"), ("tesekkurler", "tesekkur")]:
        niyet = sohbet.niyet_tahmin(sohbet.yazim_duzelt(girdi))[0]
        sonuc(f"'{girdi}' → {beklenen}", niyet == beklenen, f"(tahmin: {niyet})")

    print("Kural tabanlı")
    sonuc("hesap 2 çarpı 2", sohbet.hesapla("2 çarpı 2") == "Sonuç: 4")
    sonuc("hesap 12 artı 30", sohbet.hesapla("12 artı 30") == "Sonuç: 42")
    sonuc("sıfıra bölme", sohbet.hesapla("5 bölü 0") == "Sıfıra bölme yapamam.")
    sonuc("saat cevabı saat içeriyor", ":" in sohbet.saat_metni())

    print("Cevap üretimi")
    c = sohbet.cevap_ver("selan")
    sonuc("'selan' anlamadım demeden selamlıyor", c and "anlayamadım" not in c, f"({c})")
    c = sohbet.cevap_ver("sağ ol")
    sonuc("teşekkür cevabı üretiliyor", bool(c) and len(c) > 3, f"({c})")

    print("\nSonuç: %d geçti, %d kaldı" % (gecen, kalan))
    sys.exit(0 if kalan == 0 else 1)


if __name__ == "__main__":
    main()
