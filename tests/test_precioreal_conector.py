"""Pruebas del conector de PrecioReal para la IA (sin red: servidor falso con la forma de las respuestas reales).
python3 -m unittest discover -s tests"""
import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import radar  # noqa: E402

SALIR = "https://precioreal.com/comparador/salir/v1.ENLACE-CON-AFILIACION"
CODIGO = "CODIGO-SECRETO-123"


def oferta(tienda, precio, variante, condicion="new", stock="in_stock", envio=None, ident=None):
    return {"shop": tienda.lower().replace(" ", ""), "shopName": tienda, "price": precio, "condition": condicion,
            "variantId": variante, "stock": stock, "shipping": envio, "channel": "normal", "url": SALIR,
            "id": ident or f'["es","{tienda.lower()}","{tienda.lower()}_1","normal"]'}


VARIANTES_990 = [
    {"id": "pilot_2tb", "name": "2 TB", "attributes": {"storage": "2 TB"}},
    {"id": "pilot_1tb", "name": "1 TB", "attributes": {"storage": "1 TB"}},
    {"id": "pilot_4tb", "name": "4 TB", "attributes": {"storage": "4 TB"}},
    {"id": "mv_2tb_sin", "name": "2 TB · Sin disipador", "attributes": {"storage": "2 TB", "heatsink": "Sin disipador"}},
    {"id": "mv_2tb_con", "name": "2 TB · Con disipador", "attributes": {"storage": "2 TB", "heatsink": "Con disipador"}},
    {"id": "sin_especificar", "name": "Configuración sin especificar", "attributes": {}},
]
BUSQUEDA_990 = {"view": "search", "products": [{
    "slug": "samsung-990-pro-0b0aa102", "selectedVariantId": "mv_2tb_sin", "name": "Samsung 990 PRO",
    "brand": "Samsung", "variants": VARIANTES_990}], "interpretation": {"label": "Modelo exacto"}}
BUSQUEDA_EVO = {"view": "search", "products": [{
    "slug": "samsung-990-evo-1", "selectedVariantId": "e2", "name": "Samsung 990 EVO", "brand": "Samsung",
    "variants": [{"id": "e2", "name": "2 TB", "attributes": {"storage": "2 TB"}}]}]}


def ficha_990(variante):
    return {"view": "product", "comparisonCode": CODIGO, "product": {
        "slug": "samsung-990-pro-0b0aa102", "name": "Samsung 990 PRO", "variants": VARIANTES_990,
        "url": "https://precioreal.com/comparador/productos/samsung-990-pro-0b0aa102",
        "offers": [oferta("Caseking", 422.9, variante, envio=4.9), oferta("Neobyte", 461.91, variante),
                   oferta("Amazon", 468.31, variante), oferta("MediaMarkt", 482.91, variante, envio=0),
                   oferta("Chollos SL", 300, variante, condicion="refurbished"),
                   oferta("Agotada", 350, variante, stock="out_of_stock"),
                   oferta("Otra variante", 200, "pilot_1tb")]},
        "priceHistory": {"status": "available", "current": 422.9, "minimum": 117.81, "minimumDate": "2025-03-06",
                         "median": 204.38, "maximum": 437.34, "usualPrice": 369.9, "coveredDays": 730,
                         "url": f"https://precioreal.com/comparador/productos/samsung-990-pro-0b0aa102?variante={variante}#historial"}}


ID_RAZER = '["es","amazon","amazon_b0cbrtbsnv","normal"]'
FICHA_RAZER = {"view": "product", "comparisonCode": CODIGO,
               "checkedLink": {"shop": "amazon", "offerIds": [ID_RAZER]},
               "product": {"slug": "razer-blackshark", "name": "Razer BlackShark V2 HyperSpeed", "selectedVariantId": None,
                           "variants": [{"id": "mv_negro", "name": "Negro", "attributes": {"color": "Negro"}},
                                        {"id": "mv_blanco", "name": "Blanco", "attributes": {"color": "Blanco"}}],
                           "offers": [oferta("Amazon", 83.99, "mv_negro", ident=ID_RAZER),
                                      oferta("PcComponentes", 79.9, "mv_negro"),
                                      oferta("Fnac", 59.0, "mv_blanco")]},
               "priceHistory": {"status": "available", "minimum": 66.49, "minimumDate": "2026-12-14", "usualPrice": 87.95,
                                "maximum": 129.99, "coveredDays": 730,
                                "url": "https://precioreal.com/comparador/productos/razer-blackshark?variante=mv_negro#historial"}}
NO_LO_CONOCE = {"content": [{"type": "text", "text": "Este producto aún no está en el comparador de PrecioReal."}],
                "isError": True}
WH = {"view": "search", "products": [{
    "slug": "sony-wh-ch720n", "selectedVariantId": None, "name": "Sony WH-CH720N", "brand": "Sony",
    "variants": [{"id": "n", "name": "Negro", "attributes": {"color": "Negro"}},
                 {"id": "b", "name": "Blanco", "attributes": {"color": "Blanco"}},
                 {"id": "a", "name": "Azul", "attributes": {"color": "Azul"}}]}]}


def ficha_wh(variante):
    return {"product": {"name": "Sony WH-CH720N", "variants": WH["products"][0]["variants"],
                        "offers": [oferta("Amazon", 69.0, variante), oferta("Fnac", 72.0, variante)]},
            "priceHistory": {"status": "available", "usualPrice": 79.0, "minimum": 55.0, "minimumDate": "2026-07-10"}}


class Resp(io.BytesIO):
    def __init__(self, datos, cabeceras=None):
        super().__init__(datos)
        self.headers = cabeceras or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Falso:
    """Un PrecioReal falso que contesta como el de verdad (JSON-RPC; opcionalmente por eventos SSE)."""

    def __init__(self, herramientas, sse=False, fallo=None):
        self.herramientas, self.sse, self.fallo = herramientas, sse, fallo
        self.llamadas = []

    def __call__(self, req, timeout=None):
        if self.fallo:
            raise self.fallo
        assert req.full_url == "https://precioreal.com/mcp", req.full_url
        d = json.loads(req.data)
        self.llamadas.append((d["method"], (d.get("params") or {}).get("name"), (d.get("params") or {}).get("arguments")))
        if "id" not in d:
            return Resp(b"")
        if d["method"] == "initialize":
            res = {"protocolVersion": "2025-06-18", "serverInfo": {"name": "precioreal", "version": "0.3.0"}}
        else:
            nombre, args = d["params"]["name"], d["params"]["arguments"]
            r = self.herramientas.get(nombre)
            sc = r(args) if callable(r) else r
            res = sc if (isinstance(sc, dict) and sc.get("isError")) else \
                {"structuredContent": sc, "content": [{"type": "text", "text": json.dumps(sc)}]}
        cuerpo = json.dumps({"jsonrpc": "2.0", "id": d["id"], "result": res})
        if self.sse:
            return Resp(f"event: message\ndata: {cuerpo}\n\n".encode(), {"Content-Type": "text/event-stream"})
        return Resp(cuerpo.encode(), {"Content-Type": "application/json"})

    def herramientas_usadas(self):
        return [n for m, n, _ in self.llamadas if m == "tools/call"]


class TestConectorPrecioReal(unittest.TestCase):
    def setUp(self):
        radar.PR_MCP.update(iniciado=False, n=0)
        radar.PR_MCP.pop("sesion", None)
        with open(os.path.join(os.path.dirname(radar.__file__), "config.json"), encoding="utf-8") as f:
            self.cfg = json.load(f)
        self.cats = {"ssd": {"nombre": "SSD, M.2 y discos"}, "auriculares": {"nombre": "Auriculares"}}
        self.log = mock.patch.object(radar, "log", lambda *a, **k: None)
        self.log.start()

    def tearDown(self):
        self.log.stop()

    def consultar(self, o, falso, ctx=None):
        with mock.patch.object(radar.urllib.request, "urlopen", falso):
            return radar.precioreal_conector(o, self.cfg, {} if ctx is None else ctx)

    @staticmethod
    def sin_datos(o, ident):
        return {**{k: v for k, v in o.items() if k != "pr_conector"}, "id": ident}

    def test_no_pregunta_dos_veces(self):
        f = Falso({"check_offer_url": FICHA_RAZER})
        o = {"id": "2", "titulo": "Razer BlackShark V2 HyperSpeed", "tienda": "Amazon", "precio": 83.99,
             "destino": "https://www.amazon.es/dp/B0CBRTBSNV", "asin": "B0CBRTBSNV"}
        self.consultar(o, f)
        self.consultar(o, f)
        self.assertEqual(f.herramientas_usadas(), ["check_offer_url"])

    def o990(self, **extra):
        o = {"id": "1", "titulo": "Samsung 990 PRO SSD 2TB NVMe M.2 PCIe 4.0", "tienda": "Amazon", "precio": 349.99,
             "destino": "https://www.amazon.es/dp/B0BHJJ9Y77?tag=cacharrear0b-21", "asin": "B0BHJJ9Y77",
             "categorias": ["ssd"], "enlace": "https://www.chollometro.com/ofertas/x-1"}
        o.update(extra)
        return o

    def test_enlace_de_amazon_limpio_y_sin_su_propia_tienda(self):
        f = Falso({"check_offer_url": FICHA_RAZER})
        o = {"id": "2", "titulo": "Razer BlackShark V2 HyperSpeed", "tienda": "Amazon", "precio": 83.99,
             "destino": "https://www.amazon.es/dp/B0CBRTBSNV?tag=cacharrear0b-21&linkCode=ll1", "asin": "B0CBRTBSNV"}
        d = self.consultar(o, f)
        self.assertEqual(f.llamadas[-1][2], {"url": "https://www.amazon.es/dp/B0CBRTBSNV"})   # sin la etiqueta
        self.assertEqual(d["via"], "enlace")
        self.assertEqual((d["habitual"], d["minimo"], d["minimo_fecha"]), (87.95, 66.49, "2026-12-14"))
        self.assertEqual(d["mejor"]["tienda"], "PcComponentes")      # ni Amazon (es la del chollo) ni otra variante
        self.assertEqual(d["tiendas"], 2)

    def test_si_no_reconoce_el_enlace_busca_por_nombre(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": BUSQUEDA_990,
                   "get_product_offers": lambda a: ficha_990(a["variantId"])})
        d = self.consultar(self.o990(), f)
        self.assertEqual(f.herramientas_usadas(), ["check_offer_url", "search_products", "get_product_offers"])
        self.assertEqual(f.llamadas[-1][2], {"slug": "samsung-990-pro-0b0aa102", "variantId": "mv_2tb_sin"})
        self.assertEqual(d["via"], "busqueda")
        self.assertEqual(d["mejor"], {"tienda": "Caseking", "precio": 422.9, "envio": 4.9})  # sin reacondicionados
        self.assertEqual(d["habitual"], 369.9)
        self.assertTrue(d["url"].startswith("https://precioreal.com/comparador/productos/"))

    def test_otro_modelo_no_se_usa(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": BUSQUEDA_EVO})
        self.assertIsNone(self.consultar(self.o990(), f))
        self.assertNotIn("get_product_offers", f.herramientas_usadas())

    def test_modificador_de_mas(self):
        self.assertFalse(radar._pr_mismo_modelo("Apple AirPods Pro 3", "Apple AirPods 3", "Apple"))
        self.assertFalse(radar._pr_mismo_modelo("Crucial P3 Plus 2TB", "Crucial P3", "Crucial"))
        self.assertTrue(radar._pr_mismo_modelo("Auriculares Sony WH‑CH720N, inalámbricos", "Sony WH-CH720N", "Sony"))
        self.assertTrue(radar._pr_mismo_modelo("Sony WHCH720N", "Sony WH-CH720N", "Sony"))
        self.assertTrue(radar._pr_mismo_modelo("WD_BLACK SN850X 2TB", "WD Black SN850X", "Western Digital"))
        self.assertFalse(radar._pr_mismo_modelo("WD_BLACK SN850 2TB", "WD Black SN850X", "Western Digital"))

    def test_mismo_modelo_casos_reales(self):
        casos = [("Apple AirPods Pro 3 con estuche de carga USB-C", "Apple AirPods Pro 3", "Apple", True),
                 ("Apple AirPods Pro 3, 2 años de garantía", "Apple AirPods Pro 2", "Apple", False),
                 ("Apple AirPods Pro 3", "Apple AirPods Pro", "Apple", False),
                 ("iPhone 16 Pro 256GB", "Apple iPhone 15 Pro", "Apple", False),
                 ('Samsung Odyssey OLED G9 49" 240Hz', "Samsung Odyssey OLED G9", "Samsung", True),
                 ("PlayStation 5 Slim Digital", "PlayStation 5 Slim", "Sony", False),
                 ("Sony PlayStation 5 Slim Edición Digital", "PlayStation 5 Slim Edición Digital", "Sony", True),
                 ("Xbox Series X 1TB", "Xbox Series X", "Microsoft", True),
                 ("Microsoft Xbox Series X 1TB", "Xbox Series S", "Microsoft", False),
                 ("Western Digital WD Red Plus 4TB", "WD Red Plus", "Western Digital", True),
                 ("Disco duro externo 5 TB - Western Digital WD Easystore", "Western Digital WD Blue", "Western Digital", False),
                 ("WD Red Plus 4TB NAS", "WD Red Plus 8TB SATA III", "Western Digital", False),
                 ("Samsung Galaxy S24 Ultra 256GB", "Samsung Galaxy S24", "Samsung", False)]
        for titulo, nombre, marca, esperado in casos:
            self.assertEqual(radar._pr_mismo_modelo(titulo, nombre, marca), esperado, f"{titulo} / {nombre}")

    def test_ficha_con_referencia(self):
        busqueda = {"products": [
            {"slug": "wd-red-plus-wd40efpx", "name": "Western Digital Red Plus WD40EFPX", "brand": "Western Digital",
             "selectedVariantId": "v4", "variants": [{"id": "v4", "name": "4 TB", "attributes": {"storage": "4 TB"}}]},
            {"slug": "wd-red-plus-wd20efpx", "name": "Western Digital Red Plus WD20EFPX", "brand": "Western Digital",
             "selectedVariantId": "v2", "variants": [{"id": "v2", "name": "2 TB", "attributes": {"storage": "2 TB"}}]}]}
        ficha = {"product": {"name": "Western Digital Red Plus WD40EFPX",
                             "variants": busqueda["products"][0]["variants"],
                             "url": "https://precioreal.com/comparador/productos/wd-red-plus-wd40efpx",
                             "offers": [oferta("PcComponentes", 139.9, "v4"), oferta("Amazon", 154.99, "v4")]},
                 "priceHistory": {"status": "available", "usualPrice": 149.9, "minimum": 99.0, "minimumDate": "2025-05-01"}}
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": busqueda, "get_product_offers": ficha})
        o = self.o990(titulo='WD Red Plus 4TB NAS Disco Duro Interno 3,5" – 5400 RPM, SATA 6Gb/s, 256MB Caché',
                      precio=154.99, destino="https://www.amazon.es/dp/B0GFFK7RSG", asin="B0GFFK7RSG")
        d = self.consultar(o, f)
        self.assertEqual(f.llamadas[-1][2], {"slug": "wd-red-plus-wd40efpx", "variantId": "v4"})
        self.assertEqual(d["referencia"], "WD40EFPX")
        self.assertIn("la referencia WD40EFPX no sale en el título", " ".join(radar.precioreal_conector_lineas(o)))
        self.assertIn("⚠️ Más barato en PcComponentes: 139,90 €", radar.precioreal_conector_lineas(o))
        # si la ficha de 2 TB sale antes, se salta y se usa la de 4 TB
        radar.PR_MCP.update(iniciado=False)
        al_reves = {"products": list(reversed(busqueda["products"]))}
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": al_reves, "get_product_offers": ficha})
        self.assertEqual(self.consultar(self.sin_datos(o, "8"), f)["referencia"], "WD40EFPX")
        self.assertEqual(f.llamadas[-1][2], {"slug": "wd-red-plus-wd40efpx", "variantId": "v4"})
        # con OTRA referencia en el título, no vale
        self.assertIsNone(radar._pr_mismo_modelo_por_referencia("WD Red Plus WD40EFZZ 4TB",
                                                                "Western Digital Red Plus WD40EFPX", "Western Digital"))
        # sin capacidad en la ficha, tampoco
        sin_cap = {"products": [dict(busqueda["products"][0], variants=[])]}
        radar.PR_MCP.update(iniciado=False)
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": sin_cap, "get_product_offers": ficha})
        self.assertIsNone(self.consultar(self.sin_datos(o, "9"), f))
        self.assertNotIn("get_product_offers", f.herramientas_usadas())

    def test_colores_solo_en_el_nombre(self):
        prod = {"variants": [{"id": "x", "name": "Configuración sin especificar", "attributes": {}},
                             {"id": "n", "name": "Negro", "attributes": {}}, {"id": "a", "name": "Azul", "attributes": {}},
                             {"id": "b", "name": "Blanco", "attributes": {}}]}
        self.assertEqual(radar._pr_elegir_variante(prod, "Sony WH-CH720N Negro", None), (prod["variants"][1], False))
        v, dudosa = radar._pr_elegir_variante(prod, "Sony WH-CH720N", None)
        self.assertTrue(dudosa)

    def test_consultas_cortas(self):
        self.assertEqual(radar._pr_consultas("Samsung 990 PRO SSD 2TB NVMe M.2 PCIe 4.0")[0], "samsung 990 pro 2tb")
        self.assertEqual(radar._pr_consultas('WD Red Plus 4TB NAS Disco Duro Interno 3,5" – 5400 RPM')[0], "wd red plus 4tb")
        self.assertEqual(radar._pr_consultas("Sony WH‑CH720N Negro, auriculares inalámbricos por 59€"), ["sony wh-ch720n"])
        self.assertIn("apple airpods pro 3", radar._pr_consultas("Apple AirPods Pro 3 con estuche de carga USB-C"))
        self.assertEqual(radar._pr_consultas("WD_BLACK SN850X 2TB con disipador para PS5")[0], "wd_black sn850x 2tb")
        self.assertEqual(radar._pr_consultas("Chollazo! Kingston NV3 2TB por solo 99,95 € en Amazon")[0], "kingston nv3 2tb")

    def test_variante_con_disipador(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": BUSQUEDA_990,
                   "get_product_offers": lambda a: ficha_990(a["variantId"])})
        self.consultar(self.o990(titulo="Samsung 990 PRO 2TB con disipador para PS5"), f)
        self.assertEqual(f.llamadas[-1][2]["variantId"], "mv_2tb_con")

    def test_otra_capacidad(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": BUSQUEDA_990,
                   "get_product_offers": lambda a: ficha_990(a["variantId"])})
        self.consultar(self.o990(titulo="Samsung 990 PRO 4TB NVMe"), f)
        self.assertEqual(f.llamadas[-1][2]["variantId"], "pilot_4tb")

    def test_sin_capacidad_en_el_titulo_no_adivina(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": dict(BUSQUEDA_990, products=[
            dict(BUSQUEDA_990["products"][0], selectedVariantId=None)])})
        self.assertIsNone(self.consultar(self.o990(titulo="Samsung 990 PRO NVMe M.2"), f))
        self.assertNotIn("get_product_offers", f.herramientas_usadas())

    def test_color(self):
        f = Falso({"search_products": WH, "get_product_offers": lambda a: ficha_wh(a["variantId"])})
        o = {"id": "3", "titulo": "Sony WH-CH720N", "tienda": "MediaMarkt", "precio": 59.0}
        d = self.consultar(o, f)
        self.assertTrue(d["dudosa"])
        self.assertIn("el color puede ser otro", " ".join(radar.precioreal_conector_lineas(o)))
        radar.PR_MCP.update(iniciado=False)
        f = Falso({"search_products": WH, "get_product_offers": lambda a: ficha_wh(a["variantId"])})
        d = self.consultar({"id": "4", "titulo": "Sony WH-CH720N Blanco", "tienda": "Amazon", "precio": 59.0}, f)
        self.assertEqual(f.llamadas[-1][2]["variantId"], "b")
        self.assertFalse(d["dudosa"])

    def test_reacondicionado_lote_y_gratis_no_consultan(self):
        for titulo in ("Samsung 990 PRO 2TB (Reacondicionado)", "Samsung 990 PRO 2TB Renewed"):
            f = Falso({})
            self.assertIsNone(self.consultar(self.o990(titulo=titulo), f))
            self.assertEqual(f.llamadas, [])
        f = Falso({"check_offer_url": NO_LO_CONOCE})
        self.assertIsNone(self.consultar(self.o990(titulo="Pack 2 x Samsung 990 PRO 2TB"), f))
        self.assertEqual(f.herramientas_usadas(), ["check_offer_url"])             # por nombre, no
        f = Falso({})
        self.assertIsNone(self.consultar(self.o990(categorias=["juegos_gratis"], precio=0), f))
        self.assertEqual(f.llamadas, [])

    def test_caido_no_se_espera_otra_vez(self):
        ctx = {}
        f = Falso({}, fallo=urllib.error.URLError("sin red"))
        self.assertIsNone(self.consultar(self.o990(), f, ctx))
        self.assertTrue(ctx["pr_caido"])
        f2 = Falso({"check_offer_url": FICHA_RAZER})
        self.assertIsNone(self.consultar(self.o990(), f2, ctx))
        self.assertEqual(f2.llamadas, [])

    def test_respuesta_por_eventos(self):
        f = Falso({"check_offer_url": FICHA_RAZER}, sse=True)
        d = self.consultar({"id": "2", "titulo": "Razer BlackShark V2 HyperSpeed", "tienda": "Amazon",
                            "precio": 83.99, "destino": "https://www.amazon.es/dp/B0CBRTBSNV", "asin": "B0CBRTBSNV"}, f)
        self.assertEqual(d["habitual"], 87.95)

    def test_presupuesto_y_una_sola_inicializacion(self):
        ctx = {}
        self.cfg["precioreal"]["conector"]["max_productos_ronda"] = 2
        f = Falso({"check_offer_url": FICHA_RAZER})
        for _ in range(3):
            self.consultar({"id": "2", "titulo": "Razer BlackShark V2 HyperSpeed", "tienda": "Amazon", "precio": 83.99,
                            "destino": "https://www.amazon.es/dp/B0CBRTBSNV", "asin": "B0CBRTBSNV"}, f, ctx)
        self.assertEqual(f.herramientas_usadas(), ["check_offer_url", "check_offer_url"])
        self.assertEqual([m for m, _, _ in f.llamadas].count("initialize"), 1)

    def test_amazon_de_otro_pais_busca_por_nombre(self):
        f = Falso({"search_products": BUSQUEDA_990, "get_product_offers": lambda a: ficha_990(a["variantId"])})
        self.consultar(self.o990(destino="https://www.amazon.de/dp/B0BHJJ9Y77"), f)
        self.assertEqual(f.herramientas_usadas()[0], "search_products")

    def test_apagado(self):
        self.cfg["precioreal"]["conector"]["activo"] = False
        f = Falso({})
        self.assertIsNone(self.consultar(self.o990(), f))
        self.assertEqual(f.llamadas, [])

    def test_ia_y_mensaje_sin_afiliacion_ni_codigo(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": BUSQUEDA_990,
                   "get_product_offers": lambda a: ficha_990(a["variantId"])})
        o = self.o990(precio=349.99)
        self.consultar(o, f)
        prompt = radar._ia_contenido(o, self.cats)
        self.assertIn("Comparador PrecioReal", prompt)
        self.assertIn("5 % por debajo del habitual", prompt)        # 349,99 frente a 369,90
        self.assertIn("Caseking", prompt)
        texto = radar.mensaje_comprobar(o)
        self.assertIn("📊 <b>PrecioReal</b>: habitual 369,90 €", texto)
        self.assertIn("✅ Ninguna otra tienda lo tiene más barato", texto)
        self.assertIn("buscado por nombre", texto)
        botones = radar.boton_comprobar(o)
        self.assertEqual(botones[1][0]["text"], "📊 Historial en PrecioReal")
        todo = json.dumps([o, prompt, texto, botones], ensure_ascii=False)
        self.assertNotIn("comparador/salir", todo)
        self.assertNotIn(CODIGO, todo)

    def test_otra_tienda_mas_barata(self):
        f = Falso({"check_offer_url": NO_LO_CONOCE, "search_products": BUSQUEDA_990,
                   "get_product_offers": lambda a: ficha_990(a["variantId"])})
        o = self.o990(precio=449.99)
        self.consultar(o, f)
        lineas = radar.precioreal_conector_lineas(o)
        self.assertIn("⚠️ Más barato en Caseking: 422,90 € + 4,90 € de envío", lineas)
        self.assertIn("22 % más", lineas[0])

    def test_enviar_comprobacion_lleva_precioreal(self):
        f = Falso({"check_offer_url": FICHA_RAZER})
        enviados = []
        o = {"id": "2", "titulo": "Razer BlackShark V2 HyperSpeed", "tienda": "Amazon", "precio": 83.99,
             "destino": "https://www.amazon.es/dp/B0CBRTBSNV", "asin": "B0CBRTBSNV", "categorias": ["auriculares"],
             "enlace": "https://www.chollometro.com/ofertas/x-2"}
        entorno = {k: "" for k in ("SUPER_IA_URL", "SUPER_IA_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY")}
        entorno["TELEGRAM_TOKEN"] = "t"
        with mock.patch.dict(os.environ, entorno), mock.patch.object(radar.urllib.request, "urlopen", f), \
                mock.patch.object(radar, "telegram", lambda texto, **k: enviados.append((texto, k)) or True):
            self.assertTrue(radar.enviar_comprobacion(o, self.cfg, self.cats, 5, {}, {}))
        texto, k = enviados[0]
        self.assertIn("📊 <b>PrecioReal</b>", texto)
        self.assertIn("⚠️ Más barato en PcComponentes: 79,90 €", texto)
        self.assertEqual(k["botones"][0][0]["text"], "🔥 Ver en Chollometro")
        self.assertEqual(k["botones"][1][0]["url"],
                         "https://precioreal.com/comparador/productos/razer-blackshark?variante=mv_negro#historial")

    def test_un_fallo_raro_no_tumba_el_mensaje(self):
        enviados = []
        o = {"id": "2", "titulo": "Razer BlackShark V2 HyperSpeed", "tienda": "Amazon", "precio": 83.99,
             "destino": "https://www.amazon.es/dp/B0CBRTBSNV", "categorias": ["auriculares"],
             "enlace": "https://www.chollometro.com/ofertas/x-2"}
        entorno = {k: "" for k in ("SUPER_IA_URL", "SUPER_IA_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY")}
        entorno["TELEGRAM_TOKEN"] = "t"
        f = Falso({"check_offer_url": lambda a: {"product": "esto no es un objeto", "priceHistory": [1, 2]}})
        with mock.patch.dict(os.environ, entorno), mock.patch.object(radar.urllib.request, "urlopen", f), \
                mock.patch.object(radar, "telegram", lambda texto, **k: enviados.append(texto) or True):
            self.assertTrue(radar.enviar_comprobacion(o, self.cfg, self.cats, 5, {}, {}))
        self.assertNotIn("PrecioReal</b>", enviados[0])


if __name__ == "__main__":
    unittest.main()
