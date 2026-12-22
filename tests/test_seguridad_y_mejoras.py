"""Pruebas unitarias de seguridad, corrección de bugs y ampliación de cobertura (sin red)."""
import hashlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import radar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


class _Resp(io.BytesIO):
    def __init__(self, data: bytes, headers=None, url: str = "https://ejemplo.es/"):
        super().__init__(data)
        self.headers = headers or {}
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestSinUrlsYLimites(unittest.TestCase):
    def test_enmascara_urls_ips_tokens_y_keys(self):
        s = "Fallo en https://user:pass@api.keepa.com:443/product?key=SECRETO123&domain=9"
        out = radar.sin_urls(s)
        self.assertIn("api.keepa.com", out)
        self.assertNotIn("SECRETO123", out)
        self.assertNotIn("user:pass", out)
        self.assertNotIn("/product", out)

        s2 = "Truncada /bot123456:ABC_def-789/getUpdates y ?key=OTRA_CLAVE&x=1"
        out2 = radar.sin_urls(s2)
        self.assertNotIn("123456:ABC_def-789", out2)
        self.assertNotIn("OTRA_CLAVE", out2)
        self.assertIn("/bot***", out2)
        self.assertIn("?key=***", out2)

        s3 = "IPs 192.168.1.50 y [2001:db8::1] y ::ffff:127.0.0.1 hora 12:34:56"
        out3 = radar.sin_urls(s3)
        self.assertNotIn("192.168.1.50", out3)
        self.assertNotIn("2001:db8::1", out3)
        self.assertNotIn("::ffff:127.0.0.1", out3)
        self.assertIn("12:34:56", out3)

    def test_descargar_tope_y_error_sin_url(self):
        grande = b"x" * (radar.MAX_DESCARGA_BYTES + 10)
        with mock.patch.object(radar._abridor_publico, "open", return_value=_Resp(grande)):
            with self.assertRaises(RuntimeError) as ctx:
                radar.descargar("https://api.keepa.com/product?key=TOPSECRET", intentos=0)
        self.assertNotIn("TOPSECRET", str(ctx.exception))

        with mock.patch.object(radar._abridor_publico, "open", side_effect=TimeoutError("boom")), \
                mock.patch.object(radar.time, "sleep", lambda *_: None):
            with self.assertRaises(TimeoutError):
                radar.descargar("https://api.keepa.com/product?key=TOPSECRET", intentos=0)

    def test_precioreal_json_tope(self):
        grande = b"a" * (radar.MAX_PRECIOREAL_BYTES + 1)
        logs = []
        with mock.patch.object(radar.urllib.request, "urlopen", return_value=_Resp(grande)), \
                mock.patch.object(radar, "log", logs.append):
            self.assertIsNone(radar._precioreal_json("/api/catalog/offer?key=PRSECRET"))
        self.assertTrue(logs)
        self.assertNotIn("PRSECRET", logs[0])

    def test_ia_pedir_tope(self):
        grande = b"z" * (radar.MAX_IA_BYTES + 1)
        p = {"nombre": "t", "modelo": "m", "_url": "https://ia.ejemplo/v1/chat/completions", "_clave": "k"}
        with mock.patch.object(radar.urllib.request, "urlopen", return_value=_Resp(grande)):
            with self.assertRaises(radar._FalloIA) as ctx:
                radar._ia_pedir(p, "hola")
        self.assertIn("demasiado grande", str(ctx.exception))


class TestSSRFYEsquemas(unittest.TestCase):
    def test_url_publica(self):
        for buena in (
            "https://www.amazon.es/dp/B0BHJJ9Y77",
            "http://www.chollometro.com/",
            "https://1.1.1.1/test",
            "https://[2606:4700:4700::1111]/",
        ):
            self.assertTrue(radar._url_publica(buena), buena)

        for mala in (
            "",
            "file:///etc/passwd",
            "ftp://example.com/a",
            "javascript:alert(1)",
            "http://localhost/admin",
            "http://foo.localhost/a",
            "http://printer.local/",
            "http://metadata.internal/",
            "http://intranet/",
            "http://127.0.0.1/",
            "http://10.0.0.1/",
            "http://172.16.0.5/",
            "http://192.168.1.1/",
            "http://100.64.0.1/",
            "http://169.254.169.254/latest/meta-data/",
            "http://[::1]/",
            "http://[::ffff:127.0.0.1]/",
            "http://[fe80::1]/",
            "http://127.1/",
            "http://0177.0.0.1/",
            "http://0x7f.1/",
            "http://2130706433/",
            "http://127.0.0.0x1/",
            "https://example.com.\n/",
        ):
            self.assertFalse(radar._url_publica(mala), mala)

    def test_bloquea_file_y_http_ambiguo(self):
        self.assertIsNone(radar._url("file:///etc/passwd"))
        self.assertIsNone(radar._url("httpX://evil.com"))
        self.assertEqual(radar._url("https://www.amazon.es/dp/B0BHJJ9Y77"), "https://www.amazon.es/dp/B0BHJJ9Y77")
        s = {"id": "abc", "enlace": "file:///etc/passwd"}
        with mock.patch.object(radar, "datos_de_pagina", side_effect=AssertionError("no debe abrir")):
            radar.completar_destino(s)
        self.assertIsNone(radar._pr_enlace_tienda({"destino": "httpfoo://amazon.es/dp/B0BHJJ9Y77"}))
        self.assertEqual(radar.afiliar_amazon("httpfoo://www.amazon.es/dp/B0BHJJ9Y77", "tag-21"),
                         "httpfoo://www.amazon.es/dp/B0BHJJ9Y77")
        self.assertEqual(radar.botones({"enlace": "javascript:alert(1)", "destino": "file:///etc/passwd"}), [])

    def test_bloquea_ssrf_en_descargar_y_redirecciones(self):
        with mock.patch.object(radar._abridor_publico, "open", side_effect=AssertionError("no debe conectar")):
            with self.assertRaises(ValueError):
                radar.descargar("http://169.254.169.254/latest/meta-data/", intentos=0)

        h = radar._RedireccionPublica()
        req = radar.urllib.request.Request("https://www.chollometro.com/visit/threadmain/1")
        with self.assertRaises(ValueError):
            h.redirect_request(req, None, 302, "Found", {}, "http://127.0.0.1/secret")

        def redir_ssrf(req_, timeout=None):
            raise urllib.error.HTTPError(req_.full_url, 302, "Found", {"Location": "http://169.254.169.254/"}, None)

        with mock.patch.object(radar._abridor_sin_redireccion, "open", redir_ssrf):
            self.assertEqual(radar.seguir_redirecciones("https://amzn.to/abc"), "")
            self.assertIsNone(radar.destino_real("https://www.chollometro.com/visit/threadmain/1"))
            self.assertIsNone(radar._resolver_acortador("https://amzn.to/abc"))


class TestTelegramYEstado(unittest.TestCase):
    def setUp(self):
        radar.AUTORES_PUB.clear()

    def test_recoger_publicacion_autorizacion_y_anonimo(self):
        cfg = {"publicaciones": {"activo": True, "grupo": "CacharrearconJuan"}}
        chat_bot = {"id": -100123, "type": "supergroup"}
        llamadas_admin = []

        def fake_api(metodo, datos):
            if metodo == "getChatAdministrators":
                llamadas_admin.append(1)
                return True, "", {"ok": True, "result": [{"user": {"id": 111, "is_bot": False}}]}
            return True, "", {"ok": True, "result": {"message_id": 10}}

        with mock.patch.dict(os.environ, {"TELEGRAM_TOKEN": "t", "TELEGRAM_CHAT_ID": "-100123"}), \
                mock.patch.object(radar, "telegram_api", fake_api), \
                mock.patch.object(radar, "precio_ahora", return_value={"precio": 10.0, "disponible": True, "fuente": "PrecioReal"}), \
                mock.patch.object(radar, "_resolver_acortador", return_value="https://www.amazon.es/dp/B0BHJJ9Y77"):
            estado = {}
            # /lista en grupo del bot: no se toca ni consulta admins
            self.assertFalse(radar.recoger_publicacion(
                {"message_id": 1, "chat": chat_bot, "from": {"id": 222}, "text": "/lista"}, False, estado, cfg))
            self.assertEqual(llamadas_admin, [])

            # No admin reenvía publicación -> se ignora devolviendo True
            self.assertTrue(radar.recoger_publicacion(
                {"message_id": 2, "chat": chat_bot, "from": {"id": 222}, "forward_date": 123,
                 "text": "SSD 10 € https://www.amazon.es/dp/B0BHJJ9Y77"}, False, estado, cfg))
            self.assertEqual(estado["publicaciones"], {})
            self.assertEqual(len(llamadas_admin), 1)

            # No admin pega enlace de la comunidad -> se ignora devolviendo True
            self.assertTrue(radar.recoger_publicacion(
                {"message_id": 3, "chat": chat_bot, "from": {"id": 222},
                 "text": "https://t.me/CacharrearconJuan/55"}, False, estado, cfg))
            self.assertEqual(estado["publicaciones"], {})

            # Admin anónimo (from.is_bot=True + sender_chat.id=grupo) reenvía -> permitido
            self.assertTrue(radar.recoger_publicacion(
                {"message_id": 4, "chat": chat_bot, "from": {"id": 1087968824, "is_bot": True},
                 "sender_chat": {"id": -100123}, "forward_date": int(time.time()),
                 "text": "SSD 10 € https://www.amazon.es/dp/B0BHJJ9Y77"}, False, estado, cfg))
            self.assertIn("r4", estado["publicaciones"])

    def test_keepa_rss_hashea_vistos_y_lee_antiguos(self):
        xml = (b"<rss><channel>"
               b"<item><title>Prod A 10 EUR</title><guid>guid-antiguo</guid><link>https://www.amazon.es/dp/B0AAAAAAAA</link></item>"
               b"<item><title>Prod B 20 EUR</title><guid>guid-nuevo</guid><link>https://www.amazon.es/dp/B0BBBBBBBB</link></item>"
               b"</channel></rss>")
        estado = {"keepa_rss": {"iniciado": True, "vistos": ["guid-antiguo"]}}
        enviados = []
        with mock.patch.dict(os.environ, {"KEEPA_RSS": "https://keepa.com/rss?key=SECRET"}), \
                mock.patch.object(radar, "descargar", return_value=xml), \
                mock.patch.object(radar, "enriquecer_amazon", lambda *a: None), \
                mock.patch.object(radar, "enriquecer_precioreal", lambda *a: None), \
                mock.patch.object(radar, "asegurar_afiliado", lambda *a: None), \
                mock.patch.object(radar, "keepa_grafica_bytes", return_value=None), \
                mock.patch.object(radar, "telegram", lambda *a, **k: enviados.append(a[0]) or True), \
                mock.patch.object(radar, "guardar_json", lambda *a: None), \
                mock.patch.object(radar.time, "sleep", lambda *a: None):
            n = radar.keepa_rss({}, estado, False, {}, {}, {})
        self.assertEqual(n, 1)
        self.assertIn("Prod B", enviados[0])
        esperado = "h:" + hashlib.sha256(b"guid-nuevo").hexdigest()[:20]
        self.assertIn(esperado, estado["keepa_rss"]["vistos"])
        self.assertNotIn("guid-nuevo", estado["keepa_rss"]["vistos"])


class TestBugsCorregidos(unittest.TestCase):
    def test_resumen_semanal_marca_solo_si_ok(self):
        cfg = {"resumen_semanal": {"activo": True, "dia": 6, "hora": 20}}
        fijo = datetime(2026, 12, 20, 21, 0, tzinfo=radar.ZoneInfo("Europe/Madrid"))  # domingo
        estado = {"semana": [{"ts": time.time(), "t": "SSD", "c": ["ssd"], "g": 300, "p": 50.0, "d": None, "e": None}]}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "-100123"}), \
                mock.patch.object(radar, "datetime") as mdt, \
                mock.patch.object(radar, "telegram_api", return_value=(False, "timeout", {})):
            mdt.now.return_value = fijo
            self.assertFalse(radar.resumen_semanal(cfg, estado, {"ssd": {"emoji": "💾"}}))
            self.assertNotIn("resumen_enviado", estado)
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "-100123"}), \
                mock.patch.object(radar, "datetime") as mdt, \
                mock.patch.object(radar, "telegram_api", return_value=(True, "", {})):
            mdt.now.return_value = fijo
            self.assertTrue(radar.resumen_semanal(cfg, estado, {"ssd": {"emoji": "💾"}}))
            self.assertEqual(estado["resumen_enviado"], fijo.strftime("%G-%V"))

    def test_marcar_agotadas_reintenta_y_no_reconsulta(self):
        estado = {"mensajes": {"1": {"m": 99, "f": False, "t": "Oferta", "b": [],
                                     "e": "https://www.chollometro.com/ofertas/x-1",
                                     "ts": time.time(), "chk": 0}}}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "-100123"}), \
                mock.patch.object(radar, "datos_de_pagina", return_value={"caducada": True}) as mpag, \
                mock.patch.object(radar, "telegram_api", return_value=(False, "500 temporary error", {})):
            self.assertEqual(radar.marcar_agotadas(estado, {}, {}), 0)
            self.assertTrue(estado["mensajes"]["1"]["agotada"])
            self.assertEqual(mpag.call_count, 1)

            # Segunda ronda: ya marcada agotada, no vuelve a consultar Chollometro
            self.assertEqual(radar.marcar_agotadas(estado, {}, {}), 0)
            self.assertEqual(mpag.call_count, 1)

        # Error permanente: se borra de mensajes
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "-100123"}), \
                mock.patch.object(radar, "telegram_api", return_value=(False, "Bad Request: message to edit not found", {})):
            self.assertEqual(radar.marcar_agotadas(estado, {}, {}), 0)
            self.assertNotIn("1", estado["mensajes"])

    def test_boundary_aleatorio(self):
        b = []
        with mock.patch.object(radar, "_manda", lambda m, d, cuerpo, cab, e, f: (b.append(cab["Content-Type"]), (True, "", {"ok": True}))[1]):
            radar._telegram_subir_foto({"chat_id": "1"}, b"\x89PNG\r\n\x1a\nxxx")
            radar._telegram_subir_foto({"chat_id": "1"}, b"\x89PNG\r\n\x1a\nxxx")
        self.assertNotEqual(b[0], b[1])
        self.assertRegex(b[0], r"boundary=----radar[0-9a-f]{24}$")

    def test_ronda_fallo_total_ejecuta_tareas_independientes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta_est = Path(tmp) / "estado.json"
            ruta_of = Path(tmp) / "ofertas.json"
            llamadas = []
            cfg = {"grados_minimos": 200, "paginas_listado": ["https://www.chollometro.com/"]}
            with mock.patch.object(radar, "RUTA_ESTADO", ruta_est), \
                    mock.patch.object(radar, "RUTA_OFERTAS", ruta_of), \
                    mock.patch.object(radar, "descubrir", return_value=({}, 1, 1, 0)), \
                    mock.patch.object(radar, "atender_comandos", lambda e, c=None: llamadas.append(("cmd", c))), \
                    mock.patch.object(radar, "vigilar_publicaciones", lambda c, e: llamadas.append(("pub", c))), \
                    mock.patch.object(radar, "keepa_rss", lambda *a: llamadas.append(("rss", True))), \
                    mock.patch.object(radar, "vigilar_precios", lambda *a: llamadas.append(("vig", True))), \
                    mock.patch.object(radar, "resumen_semanal", lambda *a: llamadas.append(("res", True))):
                rc = radar.ronda(cfg, [], None)
        self.assertEqual(rc, 2)
        self.assertIn(("cmd", cfg), llamadas)
        self.assertIn(("pub", cfg), llamadas)
        self.assertIn(("rss", True), llamadas)


class TestCoberturaYMejoras(unittest.TestCase):
    def test_descubrir_rota_cuatro_busquedas(self):
        cfg = {
            "feeds_rss": [],
            "paginas_listado": ["https://www.chollometro.com/"],
            "paginas_busqueda": [f"https://www.chollometro.com/search?q=q{i}" for i in range(6)],
        }
        estado = {}
        vistas = []
        with mock.patch.object(radar, "descargar", lambda u, *a, **k: (vistas.append(u), b"")[1]), \
                mock.patch.object(radar, "hilos_en_html", lambda _: {}):
            radar.descubrir(cfg, estado)
            self.assertEqual(estado["ronda_busqueda"], 4)
            radar.descubrir(cfg, estado)
            self.assertEqual(estado["ronda_busqueda"], 2)
        self.assertEqual(vistas[1:5], [f"https://www.chollometro.com/search?q=q{i}" for i in (0, 1, 2, 3)])
        self.assertEqual(vistas[6:10], [f"https://www.chollometro.com/search?q=q{i}" for i in (4, 5, 0, 1)])

    def test_palabras_minipc_y_redes(self):
        cats_txt, glob, probs = radar.leer_palabras()
        self.assertEqual(probs, [])
        cats = radar.compilar_categorias(cats_txt)
        ex = radar.compilar_lista(glob)
        cfg = {"juegos": {"avisar_gratis": True}}
        self.assertIn("pc_de_sobremesa_y_mini_pc", radar.clasificar({"titulo": "Beelink SER5"}, cats, cfg, ex))
        self.assertIn("pc_de_sobremesa_y_mini_pc", radar.clasificar({"titulo": "GMKtec N150"}, cats, cfg, ex))
        self.assertIn("redes_y_wifi", radar.clasificar({"titulo": "Ugreen DXP2800 NAS"}, cats, cfg, ex))
        self.assertIn("redes_y_wifi", radar.clasificar({"titulo": "TP-Link Switch 2,5G"}, cats, cfg, ex))
        self.assertIn("redes_y_wifi", radar.clasificar({"titulo": "TP-Link Switch 2.5G"}, cats, cfg, ex))
        self.assertIn("redes_y_wifi", radar.clasificar({"titulo": "GL.iNet Flint 2"}, cats, cfg, ex))
        self.assertNotIn("redes_y_wifi", radar.clasificar({"titulo": "Nintendo Switch 2"}, cats, cfg, ex))
        self.assertNotIn("redes_y_wifi", radar.clasificar({"titulo": "Switch 2"}, cats, cfg, ex))
        self.assertNotIn("redes_y_wifi", radar.clasificar({"titulo": "Móvil 5G 256GB"}, cats, cfg, ex))

    def test_vigilar_precios_usa_precioreal_y_grafica_solo_al_avisar(self):
        cfg = {"vigilar": {"cada_min": 0}, "afiliados": {"amazon_tag": "tag-21"}}
        estado = {"precios": {"B0BHJJ9Y77": {"referencia": 100.0, "comprobado": 0, "nombre": "SSD"}}}
        enviados = []
        graficas = []
        with mock.patch.object(radar, "productos_vigilados", return_value=[{"asin": "B0BHJJ9Y77", "nombre": "SSD"}]), \
                mock.patch.object(radar, "guardar_json", lambda *a: None), \
                mock.patch.object(radar, "keepa_grafica_bytes", lambda a: (graficas.append(a), None)[1]), \
                mock.patch.object(radar, "precio_keepa_ocr", side_effect=AssertionError("no debe usar OCR")), \
                mock.patch.object(radar, "telegram", lambda txt, *a, **k: (enviados.append((txt, k)), True)[1]):
            # No disponible -> no dispara bajada ni descarga gráfica
            with mock.patch.object(radar, "_pr_precio_amazon", return_value={"precio": None, "disponible": False, "titulo": "SSD"}):
                radar.vigilar_precios(cfg, estado, False)
            self.assertEqual(enviados, [])
            self.assertEqual(graficas, [])

            # Mismo precio -> no descarga gráfica
            with mock.patch.object(radar, "_pr_precio_amazon", return_value={"precio": 100.0, "disponible": True, "titulo": "SSD"}):
                radar.vigilar_precios(cfg, estado, False)
            self.assertEqual(enviados, [])
            self.assertEqual(graficas, [])

            # Bajada -> descarga gráfica y avisa en texto aunque no haya gráfica
            with mock.patch.object(radar, "_pr_precio_amazon", return_value={"precio": 80.0, "disponible": True, "titulo": "SSD"}):
                radar.vigilar_precios(cfg, estado, False)
            self.assertEqual(graficas, ["B0BHJJ9Y77"])
            self.assertEqual(len(enviados), 1)
            self.assertIn("Amazon (PrecioReal)", enviados[0][0])
            self.assertIsNone(enviados[0][1]["foto"])

    def test_config_y_orden_proveedores_gemini(self):
        cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
        with mock.patch.dict(os.environ, {"SUPER_IA_URL": "", "SUPER_IA_KEY": "",
                                          "GROQ_API_KEY": "g", "GEMINI_API_KEY": "gm", "OPENROUTER_API_KEY": "or"}):
            nombres = [p["nombre"] for p in radar.ia_proveedores(cfg)]
        self.assertEqual(nombres, ["groq", "groq-120b", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "openrouter"])
        ofertitas = next(f for f in cfg["fuentes_extra"] if f["nombre"] == "Ofertitas")
        self.assertEqual(ofertitas["solo_categorias"],
                         ["ssd_m_2_y_discos", "ps5_y_ps4", "fire_tv", "mandos", "monitores", "redes_y_wifi"])

    def test_web_y_workflows_hardening(self):
        html_web = (RAIZ / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("const safeUrl", html_web)
        self.assertIn('safeUrl(o.enlace)', html_web)
        self.assertIn('safeUrl(o.imagen)', html_web)
        self.assertIn('safeUrl(o.keepa)', html_web)
        self.assertIn('safeUrl(o.precioreal.enlace)', html_web)
        self.assertIn('${esc(c.emoji)}', html_web)
        self.assertIn('${esc(icono)}', html_web)

        wf = (RAIZ / ".github" / "workflows" / "radar.yml").read_text(encoding="utf-8")
        self.assertIn('cron: "14,44 * * * *"', wf)
        self.assertIn("fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09", wf)
        self.assertIn("ece7cb06caefa5fff74198d8649806c4678c61a1", wf)
        self.assertIn("GEMINI_API_KEY", wf)
        self.assertIn("packages.microsoft.com", wf)
        self.assertIn("push_auth _estado estado", wf)
        self.assertNotIn("cp datos/estado.json datos/ofertas.json _site/", wf)
        self.assertNotIn("x-access-token:${GH_TOKEN}@github.com", wf)

        wf2 = (RAIZ / ".github" / "workflows" / "comprobar-palabras.yml").read_text(encoding="utf-8")
        self.assertIn("fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09", wf2)
        self.assertIn("contents: read", wf2)

        self.assertIn("Pillow==", (RAIZ / "requirements.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
