"""Pruebas del 16-dic: tus publicaciones a mano (si suben de precio o se agotan, aviso para borrarlas).
Sin red: Telegram, PrecioReal y Keepa falsos. python3 -m unittest discover -s tests"""
import json
import os
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import radar  # noqa: E402

GRUPO_BOT = "-100123"
YO, OTRO = 111, 222
AHORA = time.time()


def u16(s):
    return len(s.encode("utf-16-le")) // 2


def entidad(texto, trozo, tipo, url=None):
    i = texto.index(trozo)
    d = {"type": tipo, "offset": u16(texto[:i]), "length": u16(trozo)}
    if url:
        d["url"] = url
    return d


def cfg():
    with open(os.path.join(os.path.dirname(radar.__file__), "config.json"), encoding="utf-8") as f:
        return json.load(f)


CAPTION = "🔥 OFERTA 🔥\nSamsung 990 PRO 2TB NVMe M.2\n💶 149,99 € 199,99 € (−25%)\n👉 Cómpralo aquí"


def publicacion(**extra):
    """Una publicación tuya con foto: enlace escondido en «Cómpralo aquí» y el precio de antes tachado."""
    m = {"message_id": 8478, "date": int(AHORA - 3 * 86400), "caption": CAPTION, "photo": [{"file_id": "x"}],
         "caption_entities": [entidad(CAPTION, "199,99 €", "strikethrough"),
                              entidad(CAPTION, "Cómpralo aquí", "text_link", "https://amzn.to/3abcd")]}
    m.update(extra)
    return m


class Telegram:
    """Telegram falso: apunta todo lo que se le pide."""

    def __init__(self, reenviar=None, updates=None):
        self.llamadas, self.reenviar, self.updates = [], reenviar, updates or []

    def api(self, metodo, datos):
        self.llamadas.append((metodo, datos))
        if metodo == "getChatAdministrators":
            return True, "", {"ok": True, "result": [{"user": {"id": YO, "is_bot": False}},
                                                     {"user": {"id": 999, "is_bot": True}}]}
        if metodo == "forwardMessage":
            if self.reenviar is None:
                return False, '400: {"description":"Bad Request: message to forward not found"}', {}
            return True, "", {"ok": True, "result": dict(self.reenviar, message_id=5001)}
        if metodo == "getUpdates":
            return True, "", {"ok": True, "result": self.updates}
        return True, "", {"ok": True, "result": {"message_id": 7000}}

    def metodos(self):
        return [m for m, _ in self.llamadas]

    def textos(self):
        return [d.get("text", "") for m, d in self.llamadas if m == "sendMessage"]


class Base(unittest.TestCase):
    def setUp(self):
        radar.AUTORES_PUB.clear()
        self.cfg = cfg()
        self.tg = Telegram()
        self.enviados = []
        self.lectura = {"precio": 149.99, "disponible": True, "fuente": "PrecioReal"}
        self.parches = [
            mock.patch.dict(os.environ, {"TELEGRAM_TOKEN": "t", "TELEGRAM_CHAT_ID": GRUPO_BOT}),
            mock.patch.object(radar, "telegram_api", lambda m, d: self.tg.api(m, d)),
            mock.patch.object(radar, "telegram", lambda texto, **k: self.enviados.append((texto, k)) or True),
            mock.patch.object(radar, "precio_ahora", lambda u, c, ctx: self.lectura),
            mock.patch.object(radar, "_resolver_acortador",
                              lambda u: "https://www.amazon.es/dp/B0BHJJ9Y77?tag=cacharrear0b-21"),
            mock.patch.object(radar, "log", lambda *a, **k: None),
        ]
        for p in self.parches:
            p.start()

    def tearDown(self):
        for p in reversed(self.parches):
            p.stop()


class TestLeerPublicacion(unittest.TestCase):
    def test_precio_tachado_y_emojis_delante(self):
        self.assertEqual(radar.precio_publicado(publicacion()), 149.99)

    def test_antes_cupon_y_envio_no_son_el_precio(self):
        t = 'Monitor LG 27" por 199€ (antes 249€), cupón de 20€ y 4,99€ de envío'
        self.assertEqual(radar.precio_publicado({"text": t}), 199)
        self.assertEqual(radar.precio_publicado({"text": "-10€ con el cupón: el SSD queda a 89,99€"}), 89.99)
        self.assertEqual(radar.precio_publicado({"text": "Tarjeta regalo de 50€ por 45€"}), 45)

    def test_de_x_a_y(self):
        self.assertEqual(radar.precio_publicado({"text": "Bajada: de 40€ a 25,99€"}), 25.99)

    def test_lineas_del_radar(self):
        t = ("💶 12,04 € 21 € (−43%)\n📉 Ya estuvo a 10,99 €\n"
             "📊 PrecioReal: habitual 16,12 € (este, 25 % menos) · mínimo 12,04 €")
        self.assertEqual(radar.precio_publicado({"text": t}), 12.04)
        self.assertEqual(radar.precio_publicado({"text": "SSD Crucial 1TB 59€\nYa estuvo a 49€"}), 59)

    def test_guion_del_titulo_y_otros_formatos(self):
        self.assertEqual(radar.precio_publicado({"text": "Samsung 990 PRO 2TB - 149,99€"}), 149.99)
        self.assertEqual(radar.precio_publicado({"text": "Precio: €24,99"}), 24.99)
        self.assertEqual(radar.precio_publicado({"text": "Portátil a 1.299€"}), 1299)
        self.assertEqual(radar.precio_publicado({"text": "La primera 50€"}), 50)     # «era» dentro de otra palabra
        self.assertIsNone(radar.precio_publicado({"text": "Mirad qué disco más bonito"}))
        self.assertEqual(radar.precio_publicado({"text": "Samsung 990 199€"}), 199)            # no 990.199 €
        self.assertEqual(radar.precio_publicado({"text": "WD Red 4TB 5400 RPM 129,90€"}), 129.9)

    def test_enlaces_y_titulo(self):
        m = publicacion(reply_markup={"inline_keyboard": [[{"text": "Amazon", "url": "https://www.amazon.es/dp/B0X"}]]})
        texto = "Vídeo: https://youtu.be/abc y amzn.eu/d/xyz"
        m2 = {"text": texto, "entities": [entidad(texto, "https://youtu.be/abc", "url"),
                                          entidad(texto, "amzn.eu/d/xyz", "url")]}
        self.assertEqual(radar._enlaces_de(m), ["https://amzn.to/3abcd", "https://www.amazon.es/dp/B0X"])
        self.assertEqual([u for u in radar._enlaces_de(m2) if radar._es_tienda(u)], ["https://amzn.eu/d/xyz"])
        self.assertEqual(radar._titulo_publicacion(CAPTION), "Samsung 990 PRO 2TB NVMe M.2")
        # caso real del 16-dic: reenvió un aviso del radar; el título es la segunda línea, no la cabecera
        aviso = ("🟠 AMAZON  ·  🔥 306°\nAuriculares con Micrófono Hyperx Cloud Earbuds II\n"
                 "💶 19,99 € 28,72 € (−30%)\n🟢 PrecioReal: buen precio")
        self.assertEqual(radar._titulo_publicacion(aviso), "Auriculares con Micrófono Hyperx Cloud Earbuds II")
        self.assertEqual(radar.precio_publicado({"text": aviso}), 19.99)
        self.assertEqual(radar._titulo_de({"t": "🟠 AMAZON · 🔥 306°"}), "Tu publicación")    # ya guardados así
        self.assertTrue(radar._es_tienda("https://www.xbox.com/es-ES/games"))      # x.com no se cuela
        self.assertFalse(radar._es_tienda("https://t.me/CacharrearconJuan/1"))


class TestRecoger(Base):
    def test_reenviada_vieja_y_mas_cara_se_avisa_ya(self):
        self.lectura = {"precio": 179.99, "disponible": True, "fuente": "PrecioReal"}
        msg = publicacion(message_id=40, chat={"id": int(GRUPO_BOT), "type": "supergroup"}, **{"from": {"id": YO}},
                          forward_origin={"type": "user", "date": int(AHORA - 3 * 86400)})
        estado = {}
        self.assertTrue(radar.recoger_publicacion(msg, False, estado, self.cfg))
        texto, k = self.enviados[0]
        self.assertIn("🗑️ <b>Bórrala: ya no está a ese precio</b>", texto)
        self.assertIn("La publicaste a 149,99 € · ahora 179,99 € (PrecioReal)", texto)
        self.assertEqual(k["responder_a"], 40)          # contesta a tu reenvío: así sabes cuál es
        self.assertEqual(estado["publicaciones"], {})

    def test_reenviada_que_sigue_bien(self):
        msg = publicacion(message_id=41, chat={"id": int(GRUPO_BOT), "type": "supergroup"}, **{"from": {"id": YO}},
                          forward_origin={"type": "user", "date": int(AHORA - 3 * 86400)})
        estado = {}
        radar.recoger_publicacion(msg, False, estado, self.cfg)
        self.assertIn("Sigue a 149,99 € (PrecioReal)", self.tg.textos()[0])
        p = estado["publicaciones"]["r41"]
        self.assertEqual((p["u"], p["p"], p["ok"]), ("https://www.amazon.es/dp/B0BHJJ9Y77", 149.99, True))

    def test_reenviada_sin_precio(self):
        msg = {"message_id": 42, "chat": {"id": int(GRUPO_BOT)}, "from": {"id": YO}, "text": "https://amzn.to/x",
               "forward_origin": {"type": "user", "date": int(AHORA)}}
        estado = {}
        radar.recoger_publicacion(msg, False, estado, self.cfg)
        self.assertIn("no veo el precio", self.tg.textos()[0])
        self.assertEqual(estado["publicaciones"], {})

    def test_enlace_pegado_sin_estar_en_la_comunidad(self):
        msg = {"message_id": 43, "chat": {"id": int(GRUPO_BOT)}, "from": {"id": YO},
               "text": "https://t.me/CacharrearconJuan/8478"}
        estado = {}
        self.assertTrue(radar.recoger_publicacion(msg, False, estado, self.cfg))
        self.assertIn("tengo que estar en la comunidad", self.tg.textos()[0])

    def test_enlace_pegado_estando_en_la_comunidad(self):
        self.tg.reenviar = publicacion(forward_origin={"type": "user", "date": int(AHORA - 3 * 86400)})
        msg = {"message_id": 44, "chat": {"id": int(GRUPO_BOT)}, "from": {"id": YO},
               "text": "mira esta: https://t.me/CacharrearconJuan/123/8478"}
        estado = {}
        radar.recoger_publicacion(msg, False, estado, self.cfg)
        self.assertIn(("deleteMessage", {"chat_id": GRUPO_BOT, "message_id": 5001}), self.tg.llamadas)  # copia fuera
        p = estado["publicaciones"]["c8478"]
        self.assertEqual((p["n"], p["r"], p["p"]), (8478, 44, 149.99))

    def test_en_la_comunidad_solas(self):
        msg = publicacion(message_id=9000, chat={"id": -100999, "type": "supergroup", "username": "CacharrearconJuan"},
                          **{"from": {"id": YO}}, date=int(AHORA))
        estado = {}
        self.assertTrue(radar.recoger_publicacion(msg, False, estado, self.cfg))
        p = estado["publicaciones"]["c9000"]
        self.assertEqual((p["n"], p["p"], p["t"]), (9000, 149.99, "Samsung 990 PRO 2TB NVMe M.2"))
        texto, k = self.enviados[0]
        self.assertIn("👀 <b>Vigilo tu publicación</b>", texto)
        self.assertTrue(k["silencioso"])
        self.assertEqual(k["botones"][0][0]["url"], "https://t.me/CacharrearconJuan/9000")
        # el estado es público: ni quién escribe ni chats
        guardado = json.dumps(estado)
        for x in (str(YO), "-100999", GRUPO_BOT):
            self.assertNotIn(x, guardado)

    def test_en_la_comunidad_de_otro_o_reenviado(self):
        base = {"chat": {"id": -100999, "type": "supergroup", "username": "cacharrearconjuan"}}
        estado = {}
        self.assertTrue(radar.recoger_publicacion(publicacion(**base, **{"from": {"id": OTRO}}), False, estado,
                                                  self.cfg))
        self.assertTrue(radar.recoger_publicacion(publicacion(**base, **{"from": {"id": YO}},
                                                              forward_origin={"type": "chat", "date": 1}),
                                                  False, estado, self.cfg))
        self.assertEqual(estado["publicaciones"], {})
        self.assertEqual(self.enviados, [])

    def test_editada_cambia_el_precio(self):
        chat = {"id": -100999, "type": "supergroup", "username": "CacharrearconJuan"}
        estado = {}
        radar.recoger_publicacion(publicacion(message_id=9001, chat=chat, **{"from": {"id": YO}}), False, estado,
                                  self.cfg)
        nuevo = CAPTION.replace("149,99", "139,99")
        editada = publicacion(message_id=9001, chat=chat, caption=nuevo, **{"from": {"id": YO}},
                              caption_entities=[entidad(nuevo, "199,99 €", "strikethrough")] +
                              [entidad(nuevo, "Cómpralo aquí", "text_link", "https://amzn.to/3abcd")])
        radar.recoger_publicacion(editada, True, estado, self.cfg)
        self.assertEqual(estado["publicaciones"]["c9001"]["p"], 139.99)

    def test_comandos_de_la_comunidad_no_se_contestan(self):
        comunidad = {"id": -100999, "type": "supergroup", "username": "CacharrearconJuan"}
        self.tg.updates = [{"update_id": 1, "message": {"message_id": 1, "chat": comunidad, "from": {"id": YO},
                                                        "text": "/lista"}},
                           {"update_id": 2, "message": {"message_id": 2, "chat": comunidad, "from": {"id": OTRO},
                                                        "text": "/vigilar https://www.amazon.es/dp/B0BHJJ9Y77"}},
                           {"update_id": 3, "message": {"message_id": 3, "chat": {"id": int(GRUPO_BOT)},
                                                        "from": {"id": YO}, "text": "/lista"}}]
        estado = {}
        radar.atender_comandos(estado, self.cfg)
        enviados = [d for m, d in self.tg.llamadas if m == "sendMessage"]
        self.assertEqual([d["chat_id"] for d in enviados], [int(GRUPO_BOT)])     # solo en el grupo del bot
        self.assertEqual(estado["tg_offset"], 3)
        pedido = next(d for m, d in self.tg.llamadas if m == "getUpdates")
        self.assertEqual(pedido["allowed_updates"], ["message", "edited_message"])


class TestVigilar(Base):
    def registro(self, **extra):
        p = {"u": "https://www.amazon.es/dp/B0BHJJ9Y77", "p": 149.99, "t": "Samsung 990 PRO", "f": AHORA - 3600,
             "ts": AHORA - 3600, "chk": 0, "n": 9000, "ok": True}
        p.update(extra)
        return p

    def ronda(self, estado):
        for p in estado["publicaciones"].values():
            p["chk"] = 0                       # que toque mirarla
        return radar.vigilar_publicaciones(self.cfg, estado)

    def test_keepa_necesita_dos_lecturas(self):
        self.tg.reenviar = publicacion()          # sigue publicada
        self.lectura = {"precio": 179.99, "disponible": True, "fuente": "Keepa"}
        estado = {"publicaciones": {"c9000": self.registro()}}
        self.assertEqual(self.ronda(estado), 0)
        self.assertEqual(self.ronda(estado), 1)
        texto, k = self.enviados[0]
        self.assertIn("ahora 179,99 € (Keepa)", texto)
        self.assertEqual(k["botones"][0][0]["url"], "https://t.me/CacharrearconJuan/9000")
        self.assertEqual(estado["publicaciones"], {})

    def test_sin_haber_visto_tu_precio_espera_12_horas(self):
        self.tg.reenviar = publicacion()
        self.lectura = {"precio": 179.99, "disponible": True, "fuente": "PrecioReal"}
        estado = {"publicaciones": {"c9000": self.registro(ok=False)}}
        self.assertEqual(self.ronda(estado), 0)           # recién publicada: la fuente puede ir con retraso
        estado["publicaciones"]["c9000"]["f"] = AHORA - 13 * 3600
        self.assertEqual(self.ronda(estado), 1)

    def test_agotado(self):
        self.tg.reenviar = publicacion()
        self.lectura = {"precio": None, "disponible": False, "fuente": "PrecioReal"}
        estado = {"publicaciones": {"c9000": self.registro()}}
        self.assertEqual(self.ronda(estado), 1)
        self.assertIn("ya no está disponible", self.enviados[0][0])
        self.assertIn("agotado (PrecioReal)", self.enviados[0][0])

    def test_si_ya_la_borraste_no_avisa(self):
        self.lectura = {"precio": 179.99, "disponible": True, "fuente": "PrecioReal"}
        estado = {"publicaciones": {"c9000": self.registro()}}       # reenviar=None → «not found»
        self.assertEqual(self.ronda(estado), 0)
        self.assertEqual(self.enviados, [])
        self.assertEqual(estado["publicaciones"], {})

    def test_mismo_precio_o_poco_mas_no_avisa(self):
        estado = {"publicaciones": {"c9000": self.registro()}}
        for precio in (149.99, 151.5, 120):
            self.lectura = {"precio": precio, "disponible": True, "fuente": "PrecioReal"}
            self.assertEqual(self.ronda(estado), 0)
        self.assertIn("c9000", estado["publicaciones"])

    def test_caducan_y_las_que_no_se_pueden_mirar(self):
        estado = {"publicaciones": {"c1": self.registro(ts=AHORA - 8 * 86400), "r2": self.registro(n=None, r=55)}}
        self.lectura = None
        for _ in range(6):
            self.ronda(estado)
        self.assertEqual(estado["publicaciones"], {})
        texto, k = self.enviados[-1]
        self.assertIn("No puedo comprobar el precio", texto)
        self.assertEqual(k["responder_a"], 55)

    def test_tope_por_ronda(self):
        estado = {"publicaciones": {f"c{i}": self.registro(n=i) for i in range(8)}}
        llamadas = []
        with mock.patch.object(radar, "precio_ahora", lambda u, c, ctx: llamadas.append(u) or self.lectura):
            radar.vigilar_publicaciones(self.cfg, estado)
        self.assertEqual(len(llamadas), 5)


class TestPrecioAhora(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg()
        self.keepa = mock.patch.object(radar, "precio_keepa_ocr", lambda asin: None)     # nunca a la red
        self.keepa.start()

    def tearDown(self):
        self.keepa.stop()

    def test_precioreal_oferta_exacta(self):
        sc = {"checkedLink": {"offerIds": ["amz"]}, "product": {"offers": [
            {"id": "otra", "price": 100.0, "stock": "in_stock"}, {"id": "amz", "price": 179.99, "stock": "in_stock"}]}}
        with mock.patch.object(radar, "_pr_herramienta", lambda c, n, a: sc):
            r = radar.precio_ahora("https://www.amazon.es/dp/B0BHJJ9Y77", self.cfg, {})
        self.assertEqual(r, {"precio": 179.99, "disponible": True, "fuente": "PrecioReal"})
        sc["product"]["offers"][1]["stock"] = "out_of_stock"
        with mock.patch.object(radar, "_pr_herramienta", lambda c, n, a: sc):
            self.assertFalse(radar.precio_ahora("https://www.amazon.es/dp/B0BHJJ9Y77", self.cfg, {})["disponible"])

    def test_si_precioreal_no_lo_conoce_keepa(self):
        with mock.patch.object(radar, "_pr_herramienta", lambda c, n, a: {"_error": "no está"}), \
                mock.patch.object(radar, "precio_keepa_ocr", lambda asin: {"amazon": 159.99, "nuevo": 155.0}):
            r = radar.precio_ahora("https://www.amazon.es/dp/B0BHJJ9Y77", self.cfg, {})
        self.assertEqual(r, {"precio": 155.0, "disponible": True, "fuente": "Keepa"})

    def test_otra_tienda_sin_datos(self):
        with mock.patch.object(radar, "_pr_herramienta", lambda c, n, a: {"_error": "no está"}):
            self.assertIsNone(radar.precio_ahora("https://www.pccomponentes.com/ssd?utm_source=x", self.cfg, {}))


class TestLista(unittest.TestCase):
    def test_lista_con_publicaciones(self):
        estado = {"publicaciones": {"c1": {"t": "Samsung 990 PRO", "p": 149.99, "ts": 1}}}
        with mock.patch.object(radar, "leer_vigilar", lambda: []):
            texto = radar.responder_comando(estado, "/lista", "/lista")
        self.assertIn("🗑️ <b>Tus publicaciones</b>", texto)
        self.assertIn("• Samsung 990 PRO · 149,99 €", texto)
        self.assertIn("reenvíame aquí una publicación tuya", radar.AYUDA_COMANDOS)


if __name__ == "__main__":
    unittest.main()
