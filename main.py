# -*- coding: utf-8 -*-
"""Foxia Android arayüzü (Kivy). Mantık sohbet.py'de; burada sadece ekran var."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.app import App  # noqa: E402
from kivy.uix.boxlayout import BoxLayout  # noqa: E402
from kivy.uix.button import Button  # noqa: E402
from kivy.uix.label import Label  # noqa: E402
from kivy.uix.scrollview import ScrollView  # noqa: E402
from kivy.uix.textinput import TextInput  # noqa: E402
from kivy.core.window import Window  # noqa: E402

import sohbet  # noqa: E402


class FoxiaEkrani(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=8, spacing=6, **kwargs)
        self.gecmis = Label(text="", size_hint_y=None, halign="left", valign="top",
                            markup=False, color=(1, 1, 1, 1))
        self.gecmis.bind(width=lambda s, w: setattr(s, "text_size", (w, None)),
                         texture_size=lambda s, v: setattr(s, "height", v[1]))
        self.kaydirma = ScrollView(size_hint=(1, 1))
        self.kaydirma.add_widget(self.gecmis)
        self.add_widget(self.kaydirma)

        satir = BoxLayout(size_hint=(1, None), height=110, spacing=6)
        self.giris = TextInput(hint_text="Bir şey yaz...", multiline=False, font_size=18)
        self.giris.bind(on_text_validate=self.gonder)
        gonder = Button(text="Gönder", size_hint=(0.3, 1), font_size=18)
        gonder.bind(on_release=self.gonder)
        satir.add_widget(self.giris)
        satir.add_widget(gonder)
        self.add_widget(satir)

        self._yaz("Bot", f"Merhaba, ben {sohbet.bilgi_veri().get('bot_ad', sohbet.VARSAYILAN_BOT_AD)}. "
                         "/yardim yazarsan neler yapabildiğimi görebilirsin.")

    def _yaz(self, kim, metin):
        self.gecmis.text += f"{kim}: {metin}\n\n"
        self.kaydirma.scroll_y = 0

    def gonder(self, *_):
        mesaj = self.giris.text.strip()
        if not mesaj:
            return
        self._yaz("Sen", mesaj)
        self.giris.text = ""
        try:
            cevap = sohbet.yanit(mesaj)
        except Exception as hata:  # arayüz hiç çökmesin
            cevap = f"Bir hata oluştu: {hata}"
        if cevap is not None:
            self._yaz("Bot", cevap)


class FoxiaApp(App):
    title = "Foxia"

    def build(self):
        Window.clearcolor = (0.07, 0.07, 0.1, 1)
        return FoxiaEkrani()


if __name__ == "__main__":
    FoxiaApp().run()
