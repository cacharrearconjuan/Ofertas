"""Pruebas del 16-dic: el 📊 de PrecioReal y el 💡 de la IA en el aviso que se reenvía, y su enlace de referido
en todos los enlaces a Amazon España (sin red). python3 -m unittest discover -s tests"""
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import radar  # noqa: E402

TAG = "cacharrear0b-21"
CATS = {"juguetes": {"nombre": "Juguetes", "emoji": "🧸"}, "ssd": {"nombre": "SSD, M.2 y discos", "emoji": "💾"}}
VEREDICTO = "Iguala el mínimo de los últimos 20 meses y está un 25 % por debajo del habitual (16,12 €)."


def cfg():
    with open(os.path.join(os.path.dirname(radar.__file__), "config.json"), encoding="utf-8") as f:
        return json.load(f)


def dino(**extra):
    """El chollo del ejemplo que mandó al grupo (Jurassic World), con los datos que dio PrecioReal."""
    o = {"id": "9", "titulo": "Mattel Jurassic World Dominion Uncaged Pyroraptor Juguete interactivo",
         "tienda": "Amazon", "precio": 12.04, "precio_antes": 21.0, "grados": 1230, "categorias": ["juguetes"],
         "destino": f"https://www.amazon.es/dp/B09P9NLK64?tag={TAG}", "asin": "B09P9NLK64",
         "enlace": "https://www.chollometro.com/ofertas/x-9", "precioreal": {"veredicto": "Buen precio"},
         "pr_conector": {"via": "enlace", "dudosa": False, "producto": "Pyroraptor", "habitual": 16.12,
                         "minimo": 12.04, "minimo_fecha": "2026-12-16", "dias": 620, "tiendas": 3,
                         "mejor": {"tienda": "Fnac", "precio": 15.99, "envio": None}},
         "_ia": {"que_es": "Juguete interactivo con sensores y sonidos.", "condiciones": [],
                 "ojo": ["Necesita 4 pilas AA no incluidas."], "veredicto": VEREDICTO, "encaja": True}}
    o.update(extra)
    return o


class TestEnlaceDeReferido(unittest.TestCase):
    def test_ficha_con_etiqueta_ajena(self):
        url = "https://www.amazon.es/Samsung-990/dp/B0BHJJ9Y77/ref=sr_1_1?tag=chollometro-21&ascsubtag=x&th=1"
        self.assertEqual(radar.afiliar_amazon(url, TAG), f"https://www.amazon.es/dp/B0BHJJ9Y77?tag={TAG}")

    def test_formatos_antiguos_de_ficha(self):
        for url in ("https://www.amazon.es/gp/product/B0BHJJ9Y77?tag=hardzone-21",
                    "https://amazon.es/exec/obidos/ASIN/B0BHJJ9Y77/otro-21",
                    "https://m.amazon.es/gp/aw/d/B0BHJJ9Y77?linkCode=ll1"):
            self.assertEqual(radar.afiliar_amazon(url, TAG), f"https://www.amazon.es/dp/B0BHJJ9Y77?tag={TAG}", url)

    def test_paginas_que_no_son_de_un_producto(self):
        self.assertEqual(radar.afiliar_amazon(
            "https://www.amazon.es/deal/abc123?tag=chollometro-21&ascsubtag=xyz&linkCode=ll2&ref_=cm", TAG),
            f"https://www.amazon.es/deal/abc123?tag={TAG}")
        self.assertEqual(radar.afiliar_amazon("https://luna.amazon.es/claims/home", TAG),     # el que faltaba
                         f"https://luna.amazon.es/claims/home?tag={TAG}")
        self.assertEqual(radar.afiliar_amazon("https://www.amazon.es/s?k=ssd+2tb&tag=x-21", TAG),
                         f"https://www.amazon.es/s?k=ssd+2tb&tag={TAG}")

    def test_amazon_de_otro_pais_sin_etiqueta(self):
        self.assertEqual(radar.afiliar_amazon("https://www.amazon.de/dp/B0BHJJ9Y77?tag=x-21", TAG),
                         "https://www.amazon.de/dp/B0BHJJ9Y77")
        self.assertEqual(radar.afiliar_amazon("https://www.amazon.com/s?k=ssd&tag=x-20", TAG),
                         "https://www.amazon.com/s?k=ssd")

    def test_otras_webs_no_se_tocan(self):
        for url in ("https://www.pccomponentes.com/x?tag=y", "https://amazon.es.ejemplo.com/dp/B0BHJJ9Y77",
                    "https://noamazon.es/dp/B0BHJJ9Y77", "https://www.chollometro.com/visit/threadmain/1"):
            self.assertEqual(radar.afiliar_amazon(url, TAG), url)

    def test_dos_veces_da_lo_mismo_y_sin_etiqueta_no_cambia(self):
        for url in ("https://www.amazon.es/deal/abc?tag=x-21", "https://luna.amazon.es/claims/home",
                    "https://www.amazon.es/dp/B0BHJJ9Y77"):
            una = radar.afiliar_amazon(url, TAG)
            self.assertEqual(radar.afiliar_amazon(una, TAG), una)
        self.assertEqual(radar.afiliar_amazon("https://www.amazon.es/deal/abc?tag=x-21", ""),
                         "https://www.amazon.es/deal/abc?tag=x-21")

    def test_enlace_corto(self):
        s = {"destino": "https://amzn.to/3abcd", "tienda": "Amazon", "precio": 10.0}
        with mock.patch.object(radar, "_resolver_acortador",
                               return_value="https://www.amazon.es/dp/B0BHJJ9Y77?tag=otro-21&linkCode=sl1"), \
                mock.patch.object(radar, "keepa_veredicto", return_value=None), \
                mock.patch.object(radar, "log", lambda *a, **k: None):
            radar.asegurar_afiliado(s, cfg())
        self.assertEqual(s["destino"], f"https://www.amazon.es/dp/B0BHJJ9Y77?tag={TAG}")
        self.assertEqual((s["asin"], s["afiliado"]), ("B0BHJJ9Y77", True))
        self.assertIn("keepa.com", s["keepa"])

    def test_enlace_corto_que_no_abre(self):
        s = {"destino": "https://amzn.eu/d/xyz", "tienda": "Amazon"}
        with mock.patch.object(radar, "_resolver_acortador", return_value=None), \
                mock.patch.object(radar, "log", lambda *a, **k: None):
            radar.asegurar_afiliado(s, cfg())
        self.assertEqual(s["destino"], "https://amzn.eu/d/xyz")
        self.assertNotIn("afiliado", s)

    def test_sin_red_si_no_es_corto(self):
        def sin_red(*a, **k):
            raise AssertionError("no debía conectarse")
        with mock.patch.object(radar.urllib.request, "urlopen", sin_red), \
                mock.patch.object(radar._abridor_sin_redireccion, "open", sin_red):
            s = {"destino": "https://luna.amazon.es/claims/home", "tienda": "Amazon", "asin": None}
            radar.asegurar_afiliado(s, cfg())
            self.assertEqual((s["destino"], s.get("afiliado")), (f"https://luna.amazon.es/claims/home?tag={TAG}", True))
            s = {"destino": "https://www.pccomponentes.com/x"}
            radar.asegurar_afiliado(s, cfg())
            self.assertEqual(s, {"destino": "https://www.pccomponentes.com/x"})

    def test_resolver_acortador_solo_sigue_redirecciones(self):
        saltos = iter([("https://amzn.eu/d/otro", 301), ("https://www.amazon.es/dp/B0BHJJ9Y77?tag=x-21", 302)])

        def abrir(req, timeout=None):
            destino, codigo = next(saltos)
            raise urllib.error.HTTPError(req.full_url, codigo, "Moved", {"Location": destino}, None)
        with mock.patch.object(radar._abridor_sin_redireccion, "open", abrir):
            self.assertEqual(radar._resolver_acortador("https://amzn.to/1"),
                             "https://www.amazon.es/dp/B0BHJJ9Y77?tag=x-21")

        class Pagina:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        with mock.patch.object(radar._abridor_sin_redireccion, "open", lambda req, timeout=None: Pagina()):
            self.assertIsNone(radar._resolver_acortador("https://amzn.to/2"))   # no redirige: no se adivina


class TestAvisoQueSeReenvia(unittest.TestCase):
    def setUp(self):
        self.log = mock.patch.object(radar, "log", lambda *a, **k: None)
        self.log.start()

    def tearDown(self):
        self.log.stop()

    def test_lleva_precioreal_y_la_ia(self):
        texto = radar.mensaje(dino(), CATS)
        lineas = texto.split("\n")
        pr = "📊 <b>PrecioReal</b>: habitual 16,12 € (este, 25 % menos) · mínimo 12,04 € el 16 dic 2026 🏆"
        self.assertIn(pr, lineas)
        self.assertIn(f"🤖💡 {VEREDICTO}", lineas)
        # debajo del precio y del veredicto de PrecioReal, encima de las categorías
        self.assertLess(lineas.index("🟢 PrecioReal: buen precio"), lineas.index(pr))
        self.assertLess(lineas.index(f"🤖💡 {VEREDICTO}"), lineas.index("<i>🧸 Juguetes</i>"))

    def test_trofeo_solo_si_iguala_o_bate_el_minimo(self):
        self.assertIn("🏆", radar._pr_linea_resumen(dino(precio=12.04)))
        self.assertIn("🏆", radar._pr_linea_resumen(dino(precio=11.5)))
        self.assertNotIn("🏆", radar._pr_linea_resumen(dino(precio=13.0)))

    def test_con_dudas_se_queda_en_comprobar(self):
        for dudas in ({"dudosa": True}, {"referencia": "GYW89", "via": "busqueda"}):
            o = dino()
            o["pr_conector"].update(dudas)
            aviso = radar.mensaje(o, CATS)
            self.assertNotIn("📊", aviso)
            self.assertNotIn("💡", aviso)
            comprobar = radar.mensaje_comprobar(o, radar.ia_texto(o["_ia"], o, CATS, aviso), aviso)
            self.assertIn("📊 <b>PrecioReal</b>: habitual", comprobar)
            self.assertIn(f"💡 {VEREDICTO}", comprobar)
            self.assertIn("<i>Comparado con", comprobar)

    def test_sin_datos_o_en_ingles_no_va_al_aviso(self):
        for v in ("No hay datos suficientes para saber si el precio es bueno.",
                  "Sin datos de historial: no se puede valorar.",
                  "Good price, it is the lowest we have seen."):
            o = dino(pr_conector={})
            o["_ia"]["veredicto"] = v
            self.assertNotIn("💡", radar.mensaje(o, CATS), v)

    def test_detector_de_sin_datos(self):
        for v in ("No puedo saber si es buen precio sin historial.", "No hay suficiente información de precios.",
                  "Con estos datos no se puede valorar si es buen precio.", "No es posible saber si es rebaja."):
            self.assertTrue(radar._ia_sin_datos(v), v)
        for v in (VEREDICTO, "Buen precio: un 25 % por debajo del habitual, aunque no hay historial de un año.",
                  "Precio un 43 % por debajo del anterior (21 €)."):
            self.assertFalse(radar._ia_sin_datos(v), v)

    def test_gratis_o_no_aplica_no_va_al_aviso(self):
        # caso real del 16-dic: promo «6 meses gratis de Google AI Pro» con Samsung
        v = ("No aplica análisis de precio por ser una suscripción gratuita vinculada a la compra de un "
             "dispositivo; el valor depende del coste del hardware.")
        self.assertTrue(radar._ia_sin_datos(v))
        for extra in ({"precio": None, "categorias": ["juegos_gratis"]}, {"precio": 0}):
            o = dino(pr_conector={}, **extra)
            o["_ia"]["veredicto"] = "Gratis durante seis meses, sin permanencia."
            self.assertNotIn("💡", radar.mensaje(o, CATS), extra)

    def test_sin_conector_va_el_veredicto(self):
        o = dino(pr_conector={})
        o["_ia"]["veredicto"] = "Precio un 43 % por debajo del anterior (21 €)."
        texto = radar.mensaje(o, CATS)
        self.assertNotIn("📊", texto)
        self.assertIn("🤖💡 Precio un 43 % por debajo del anterior (21 €).", texto)

    def test_sin_nada_el_aviso_queda_como_antes(self):
        o = dino(pr_conector={}, _ia=None)
        self.assertNotIn("📊", radar.mensaje(o, CATS))
        self.assertNotIn("🤖", radar.mensaje(o, CATS))

    def test_nunca_pierde_la_foto_por_esto(self):
        base = len(radar.mensaje(dino(pr_conector={}, _ia=None), CATS))
        pr = len(radar._pr_linea_resumen(dino())) + 1
        ia = len(f"🤖💡 {VEREDICTO}") + 1
        # 1) cabe el 📊 pero no el 💡: se queda solo el 📊
        o = dino(titulo="X" * (radar.LIMITE_PIE_FOTO - base - pr + len(dino()["titulo"])))
        texto = radar.mensaje(o, CATS)
        self.assertLessEqual(len(texto), radar.LIMITE_PIE_FOTO)
        self.assertIn("📊", texto)
        self.assertNotIn("💡", texto)
        # 2) no cabe ninguno: el aviso de siempre
        o = dino(titulo="X" * (radar.LIMITE_PIE_FOTO - base + len(dino()["titulo"]) - 5))
        texto = radar.mensaje(o, CATS)
        self.assertLessEqual(len(texto), radar.LIMITE_PIE_FOTO)
        self.assertNotIn("📊", texto)
        # 3) el texto ya iba sin foto (demasiado largo de por sí): van los dos
        o = dino(titulo="X" * (radar.LIMITE_PIE_FOTO + 50))
        texto = radar.mensaje(o, CATS)
        self.assertIn("📊", texto)
        self.assertIn("💡", texto)
        # 4) con la cabecera del ejemplo delante, tampoco se pasa
        o = dino(titulo="X" * (radar.LIMITE_PIE_FOTO - base - pr - ia + len(dino()["titulo"])))
        self.assertLessEqual(len(radar.mensaje(o, CATS, reserva=45)) + 45, radar.LIMITE_PIE_FOTO)

    def test_comprobar_no_repite_lo_del_aviso(self):
        o = dino()
        aviso = radar.mensaje(o, CATS)
        enviados = []
        with mock.patch.dict(os.environ, {"TELEGRAM_TOKEN": "t"}), \
                mock.patch.object(radar, "telegram", lambda texto, **k: enviados.append(texto) or True):
            self.assertTrue(radar.enviar_comprobacion(o, cfg(), CATS, 5, {}, {}, aviso=aviso))
        texto = enviados[0]
        self.assertNotIn("📊 <b>PrecioReal</b>: habitual", texto)
        self.assertNotIn("💡", texto)
        self.assertIn("✅ Ninguna otra tienda lo tiene más barato", texto)
        self.assertIn("📝 Juguete interactivo", texto)
        self.assertIn("⚠️ Necesita 4 pilas AA", texto)

    def test_revision_una_sola_vez(self):
        o = dino()
        del o["_ia"]
        o.pop("pr_conector")
        llamadas = []

        def revisar(oferta, *a, **k):
            llamadas.append(k.get("espera_max"))
            return {"veredicto": VEREDICTO, "encaja": True}
        with mock.patch.object(radar, "ia_revisar", revisar), \
                mock.patch.object(radar, "precioreal_conector", lambda *a, **k: None), \
                mock.patch.dict(os.environ, {"TELEGRAM_TOKEN": "t"}), \
                mock.patch.object(radar, "telegram", lambda texto, **k: True):
            radar.preparar_revision(o, cfg(), CATS, {}, {}, antes_del_aviso=True)
            aviso = radar.mensaje(o, CATS)
            radar.enviar_comprobacion(o, cfg(), CATS, 5, {}, {}, aviso=aviso)
        self.assertEqual(llamadas, [30])                # una vez, y con el tope de espera de antes del aviso
        self.assertIn("🤖💡", aviso)

    def test_si_la_ia_falla_el_aviso_sale_igual(self):
        o = dino()
        del o["_ia"]

        def revienta(*a, **k):
            raise RuntimeError("x")
        with mock.patch.object(radar, "ia_revisar", revienta):
            self.assertIsNone(radar.preparar_revision(o, cfg(), CATS, {}, {}, antes_del_aviso=True))
        texto = radar.mensaje(o, CATS)
        self.assertIn("📊", texto)
        self.assertNotIn("💡", texto)

    def test_un_dato_raro_no_tumba_el_aviso(self):
        o = dino(pr_conector={"habitual": "mucho", "minimo": 12.04}, _ia={"veredicto": 7})
        texto = radar.mensaje(o, CATS)
        self.assertIn("Mattel Jurassic World", texto)

    def test_estado_publico_sin_revision(self):
        o = dino()
        web = radar.para_web(o)
        self.assertNotIn("_ia", web)
        self.assertNotIn("pr_conector", web)
        json.dumps(o)                   # si se queda en seguimiento, se puede guardar


class TestDetallesIA(unittest.TestCase):
    def test_periodo_del_minimo(self):
        self.assertEqual(radar._pr_periodo(620), "los últimos 20 meses")
        self.assertEqual(radar._pr_periodo(730), "los últimos 2 años")
        self.assertEqual(radar._pr_periodo(None), "los últimos 2 años")
        self.assertEqual(radar._pr_periodo(30), "los últimos 30 días")
        self.assertIn("mínimo de los últimos 20 meses 12,04 €", radar._ia_contenido(dino(), CATS))

    def test_categoria_vacia(self):
        texto = radar.ia_texto({"que_es": "Zapatillas.", "encaja": False}, {"categorias": []}, CATS)
        self.assertIn("🤔 Puede que no sea de «tecnología»", texto)
        self.assertNotIn("«»", texto)

    def test_el_veredicto_solo_habla_del_precio(self):
        self.assertIn("habla SOLO del precio", radar.IA_SISTEMA)

    def test_tope_de_espera_por_proveedor(self):
        tiempos = []

        def urlopen(req, timeout=None):
            tiempos.append(timeout)
            raise TimeoutError()
        entorno = {"SUPER_IA_URL": "https://ia.ejemplo/v1", "SUPER_IA_KEY": "k", "GROQ_API_KEY": "g",
                   "GEMINI_API_KEY": "", "OPENROUTER_API_KEY": ""}
        with mock.patch.dict(os.environ, entorno), mock.patch.object(radar.urllib.request, "urlopen", urlopen), \
                mock.patch.object(radar, "log", lambda *a, **k: None):
            radar.ia_revisar({"titulo": "x", "precio": 1.0}, cfg(), CATS, {}, {}, espera_max=30)
        self.assertTrue(tiempos)
        self.assertLessEqual(max(tiempos), 30)


if __name__ == "__main__":
    unittest.main()
