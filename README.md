# 🔥 Radar de chollos

Vigila **Chollometro** y avisa en un **grupo de Telegram** de las **ofertas y cupones** de tecnología y gaming que la comunidad ha votado por encima de **200°**: PS5, mandos, SSD y M.2 de todo tipo, discos, portátiles y PC, Fire TV, Nintendo, Xbox, consolas portátiles, saldo, monitores, gráficas, auriculares y redes.

- **Palabras en un fichero:** `palabras.txt` se edita desde la web de GitHub, también desde el móvil.
- **Keepa en las ofertas de Amazon:** gráfica del historial de precios y botón a Keepa. Con la clave de la API de Keepa, además, un veredicto automático: 🟢 rebaja real, 🟡 poca rebaja o 🔴 no es rebaja.
- **Avisos con foto y botones:** Chollometro, la tienda y Keepa. Se pueden repartir por **temas** del grupo y llegan sin sonido de noche.
- **Web** con las destacadas y las que se están calentando. Se puede añadir a la pantalla de inicio del móvil.
- **Gratis:** GitHub Actions en un repositorio público, cada ~10 min.

Una oferta nace a 0° y va subiendo. El radar sigue las que encajan con tus palabras durante 72 h y avisa **una sola vez**, cuando pasan del mínimo. Descarta hilos de discusión y ofertas caducadas. Los cupones salen marcados con 🎟️ (se pueden quitar con `incluir_cupones: false`).

**¿Amazon u otra tienda?** Chollometro dice en cada oferta de qué tienda es, y el aviso lo pone en la primera línea: 🟠 **AMAZON**, 🔴 **ALIEXPRESS**, 🏪 el resto.

---

## Puesta en marcha

### Paso 1 · Crear el bot de Telegram
1. En Telegram busca **@BotFather** (con la marca azul de verificado) y pulsa **Iniciar**.
2. Escribe `/newbot`.
3. **Nombre** (el que se ve): por ejemplo `Radar de chollos`.
4. **Usuario**: tiene que acabar en `bot`, por ejemplo `radar_chollos_bot`. Si está cogido, prueba otro.
5. BotFather te da el **token**, algo como `7123456789:AAH...`. **Cópialo y guárdalo**: es la contraseña del bot.
6. *(Opcional)* Ponle foto con `/setuserpic` y descripción con `/setdescription`.

> Usa un bot **nuevo** solo para esto, no otro que ya tengas funcionando: si ese bot tiene un webhook, el paso 4 no funcionaría.

### Paso 2 · Crear el grupo
1. Telegram → lápiz / **Nuevo grupo** → añade **tu bot** buscándolo por su usuario → ponle nombre (p. ej. `🔥 Chollos`) → **Crear**.
2. *(Opcional, recomendado)* **Temas**, para tener cada categoría separada:
   - Abre el grupo → nombre del grupo → **Editar** (lápiz) → activa **Temas**.
   - Crea los temas que quieras (p. ej. `💾 SSD y discos`, `🎮 PS5`, `💻 Portátiles`). Lo que no tenga tema va a **General**.
3. Haz al bot **administrador**: grupo → **Editar** → **Administradores** → **Añadir administrador** → tu bot. No hace falta darle ningún permiso especial. Así nunca le bloquean los mensajes, tampoco en los temas.

### Paso 3 · Despertar al bot en el grupo
Escribe en el grupo (en **General** si usas temas):
```
/start@radar_chollos_bot
```
(con el usuario de tu bot). El bot no responde, es normal.

### Paso 4 · Sacar el id del grupo
1. En el navegador abre esta dirección, poniendo tu token:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   Ejemplo: `https://api.telegram.org/bot7123456789:AAH.../getUpdates`
2. Busca `"chat":{"id":-100…`. Ese número, **con el guion delante**, es el id del grupo. Ejemplo: `-1002233445566`.
3. Si sale `"result":[]`, vuelve a escribir `/start@tu_bot` en el grupo y recarga la página.

> ⚠️ Si activas los **temas** después de este paso, el id cambia: repite los pasos 3 y 4.

### Paso 5 · *(Opcional)* Sacar el número de cada tema
Abre un tema → mantén pulsado un mensaje → **Copiar enlace**. Saldrá algo como:
`https://t.me/c/2233445566/`**`77`**`/80` → el número del tema es el del medio: **77**.
Ponlo en `palabras.txt`, en la categoría que quieras: `tema: 77`.

### Paso 6 · Meter las claves en GitHub
En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**:

| Nombre | Valor | |
|---|---|---|
| `TELEGRAM_TOKEN` | el token del paso 1 | obligatorio |
| `TELEGRAM_CHAT_ID` | el id del paso 4, con el guion | obligatorio |
| `TELEGRAM_THREAD_ID` | un tema para todo lo que no tenga tema propio | opcional |
| `KEEPA_API_KEY` | la clave de la API de Keepa (de pago) | opcional |

Los secretos no los ve nadie aunque el repositorio sea público.

### Paso 7 · Probar
**Actions → Radar de chollos → Run workflow** → elige el modo → **Run workflow**:
1. **prueba**: tiene que llegar «🧪 Prueba del radar de chollos» al grupo, con un botón.
2. **diagnostico**: entra en la ejecución → **radar** → **Buscar chollos** y mira el registro. Comprueba que salen ofertas **con grados** (no `None°`) y «Grados leídos: 3/3». Si todo sale `None°` o con ERROR, mira el **plan B**.
3. **ronda**: la primera es silenciosa (guarda lo que ya está caliente para no inundarte) y manda «✅ Radar en marcha». A partir de ahí va solo cada 10 minutos.

### Paso 8 · Activar la web
Después de la primera ronda: **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `gh-pages` / `(root)` → Save**.
Al minuto estará en **https://cacharrearconjuan.github.io/Ofertas/**. En el móvil: menú del navegador → **Añadir a pantalla de inicio**.

---

## Añadir o quitar palabras

> **Mínimo de grados por categoría:** `💻 Portátiles` tiene `grados: 500`, así que solo avisa de portátiles con 500° o más. Los PC de sobremesa y mini PC van aparte, en `🖥️ PC de sobremesa y mini PC`, con el mínimo general (200°). Si una oferta entra en dos categorías y una tiene un mínimo más alto que el general, manda ese (un «portátil + auriculares de regalo» también espera a 500°). Y los portátiles esperan a 500° **aunque sean un error de precio**: la vía rápida no les afecta.

Abre **`palabras.txt`** en GitHub → **lápiz** → cambia → **Commit changes**. Se aplica en la siguiente ronda.

Así es una categoría. Las líneas marcadas como «opcional» **no están puestas** en tu fichero: ahora mismo todas las categorías usan el mínimo general de **200°** y **no tienen límite de precio**.

```
[💾 SSD, M.2 y discos]     ← categoría
ssd, nvme, m.2             ← entra si el título lo contiene
-macbook                   ← fuera si lo contiene
+ssd portatil              ← entra siempre, aunque haya una palabra con -
aviso: sata => ℹ️ texto    ← nota en el aviso si el título dice "sata"

grados: N                  ← opcional: otro mínimo de grados para esta categoría
precio max: N              ← opcional: solo hasta N €
tema: N                    ← opcional: a ese tema del grupo
apagada                    ← opcional: desactiva la categoría
```

Al guardar se ejecuta **Comprobar palabras**. Si sale en **verde**, el fichero se entiende bien. Si sale en **rojo**, abre la ejecución y te dice qué línea falla. También puedes lanzar el modo **palabras** a mano para ver cómo lo entiende.

---

## Keepa: ¿es una rebaja de verdad?
*(Hay un segundo comparador, PrecioReal: ver la sección siguiente.)*

- Keepa **solo existe para Amazon**: en las ofertas de otras tiendas (AliExpress, MediaMarkt…) no sale.
- **Sin cuenta ni clave** (gratis): las ofertas de Amazon llevan como foto la gráfica de precios de 90 días de Keepa y el botón **📈 Keepa**. Comprobado: la gráfica se descarga bien desde GitHub. Para verlo, lanza el modo **prueba**: además del mensaje de prueba, manda un ejemplo con una oferta real de Amazon.
- **Con clave** (`KEEPA_API_KEY`, plan de pago de la API de Keepa): además sale un veredicto:
  - 🟢 mínimo de 90 días, o rebaja de al menos un 10 % sobre la media de 90 días
  - 🟡 algo de rebaja, pero menos de lo que pides
  - 🔴 no es rebaja

  Cada oferta gasta 1 token, más 1 si hay gráfica.
- En `config.json` → `keepa`:
  - `rebaja_minima_pct`: el % que pides para el 🟢.
  - `descartar_falsas: true`: no te avisa de las 🔴.

## PrecioReal: el segundo comparador

PrecioReal es el comparador que usa ahora Chollometro. Funciona solo, **sin cuenta**, y en el aviso añade:

- **Su veredicto**, cuando Chollometro lo tiene en la oferta: 🏆 *mínimo histórico*, 🟢 *buen precio* o *buen momento*. Además, debajo de la gráfica de Keepa, sale el medidor **barato · habitual · caro**. PrecioReal solo publica veredictos cuando el precio es bueno, así que si no aparece, no quiere decir que sea caro.
- **Chollos anteriores** del mismo producto:
  - 🏆 *más barato que en los chollos anteriores*, o
  - 📉 *ya estuvo a 107,56 € (nov 2025)*.
- **Otras tiendas**, solo si PrecioReal está seguro de que es el mismo modelo y capacidad:
  - ⚠️ *más barato en MediaMarkt: 219 €*,
  - 🟰 *mismo precio en…*, o
  - ✅ *más barato que en…*.
- El botón **📊 PrecioReal**, al lado de **📈 Keepa**. También en los avisos de `vigilar.txt` y en la web.

Ojo: los botones de compra de la web de PrecioReal llevan su propio enlace de afiliado, no el tuyo. El tuyo va en el botón 🛒 Amazon del aviso.

En `config.json` → `precioreal`:
- `activo: false` lo quita todo.
- `imagen: false` quita el medidor de la imagen.
- `otras_tiendas: false` quita la comparación con otras tiendas.

La parte de chollos anteriores y otras tiendas sale de la web de PrecioReal, que no tiene una API pública documentada. Si un día cambia, el aviso sigue llegando igual, solo que sin esas líneas.

---

## Ajustes generales (`config.json`)
| Clave | Para qué |
|---|---|
| `grados_minimos` | mínimo general de grados (200) |
| `tiendas_permitidas` | vacío = todas; p. ej. `["Amazon", "AliExpress"]` |
| `temas_por_tienda` | manda cada tienda a su tema del grupo, p. ej. `{"Amazon": 12, "AliExpress": 13}` (gana al tema de la categoría) |
| `incluir_cupones` | `true` = también cupones; `false` = solo ofertas |
| `silencio` | de 00:30 a 08:00 los avisos llegan sin sonido |
| `horas_seguimiento` | cuánto se espera a que una oferta se caliente (72 h) |
| `max_avisos_por_ronda` | tope de avisos cada 10 min (10); el resto sale en la siguiente ronda |

---

## Juegos y otras fuentes

- **Juegos:** los de cualquier plataforma (PS5, PS4, Switch, Xbox, PC…) **no avisan nunca, salvo que sean gratis** (🎁 Gratis: juego, app o suscripción). Las consolas y los accesorios sí avisan: se distinguen porque llevan alguna palabra de la sección `[🕹️ No son juegos]` de `palabras.txt` (consola, mando, auriculares…). Si un accesorio se quedara fuera por error, añade allí su palabra. Para no recibir ni los gratis: `config.json` → `juegos` → `avisar_gratis: false`.
- **🎁 Gratis: juegos, apps y suscripciones.** Llegan los juegos gratis, las apps y programas gratis (apps de pago gratis del Play Store, «1 año GRATIS de Norton 360»…) y las pruebas gratis de suscripciones (Spotify, Netflix, Audible, Kindle Unlimited, Game Pass…).
  - En los listados de Chollometro solo hay el grupo principal, así que el bot los detecta por el título y la tienda.
  - Justo antes de avisar abre la oferta y lo confirma con los grupos de Chollometro («Totalmente gratis», «Aplicaciones Android», «Aplicaciones y software», «Antivirus», «Juegos gratis»…).
  - No cuentan las recopilaciones de rebajas, aunque Chollometro las ponga a 0 €, ni las muestras gratis, ni los regalos de bancos, ni las pruebas de coches y cosas parecidas.
  - Nada de Nintendo, tampoco gratis.
- **Otras fuentes** (`config.json` → `fuentes_extra`): **Ofertitas** y **HardZone**.
  - No tienen votos, así que el criterio es otro: tienen que encajar con tus palabras y llevar **al menos un 20 % de descuento** (`descuento_minimo`).
  - Salen marcadas con 🏷️ −XX % y el nombre de la fuente.
  - Ofertitas enlaza a Amazon a través de su propia web (`ofertitas.es/tienda/?asin=…`). El bot saca de ahí el producto y pone el botón de Amazon con **tu** etiqueta. Si la oferta ya no existe o no tiene enlace a la tienda, no se avisa.
  - La primera vez que se lee una fuente nueva no se avisa de nada, para no inundar el grupo.
  - Para apagar una: `"activa": false`.
- **Sin repetidos:** no se vuelve a avisar del mismo producto de Amazon (mismo ASIN) en 3 días, venga de la fuente que venga, salvo que esté al menos un 3 % más barato. Entre webs distintas también se comparan los títulos: capacidad, modelo y variante tienen que coincidir. Por ejemplo, «Toshiba Canvio 4TB» es el mismo producto en Chollometro y en Ofertitas, pero «SanDisk Extreme» y «SanDisk Ultra» no.
- **Nintendo:** la categoría está apagada y Nintendo queda fuera también de mandos, auriculares, saldo, consolas portátiles y monitores. Las tarjetas microSD «para Switch» siguen llegando, porque son almacenamiento.
- **Merchandising:** huchas, lámparas, figuras, tazas, camisetas… de videojuegos quedan fuera siempre (sección `[⛔ Excluir siempre]` de `palabras.txt`).

## Tu enlace de Amazon Afiliados

- El botón 🛒 Amazon de cada aviso va a `https://www.amazon.es/dp/ASIN?tag=cacharrear0b-21`. Ese `tag` es tu ID de afiliado: es lo mismo que lleva el enlace que te da Amazon, solo que sin los parámetros extra (`linkCode`, `linkId`, `ref`…).
- **Desde el 16-dic-2026, en todos los enlaces a Amazon España**, no solo en las fichas de producto: también en los enlaces cortos (`amzn.to`, `amzn.eu`, `a.co`, que se abren para ver adónde llevan), en las páginas de ofertas o de búsqueda y en Amazon Luna. Si el enlace traía la etiqueta de otro (Chollometro, HardZone, Ofertitas…), se cambia por la tuya. Vale para los avisos, la web y el resumen semanal.
- Amazon de otro país (`.de`, `.fr`, `.it`, `.com`…): el enlace va limpio, sin etiqueta, porque la tuya es de Amazon España.
- Los botones 📈 Keepa y 📊 PrecioReal no son de Amazon: si alguien compra entrando por ellos, cuenta para esas webs, no para ti.
- **Para ver en tus informes qué viene del radar:** en la Central de Afiliados, entra en **Gestionar ID de seguimiento** y crea uno nuevo (Amazon le añade `-21` al final). Luego cámbialo en `config.json` → `afiliados` → `amazon_tag`. Las ganancias van a la misma cuenta, pero en los informes puedes filtrar por ese ID.
- Para comprobar un enlace, la Central de Afiliados tiene un **verificador de enlaces**.

---

## Vigilar el precio de productos concretos (`vigilar.txt`)

Pega en `vigilar.txt` un enlace de Amazon por línea (opcional: ` | nombre`). La primera vez llega al grupo un «👀 Vigilando precio» con el precio actual; después, un **📉 BAJADA DE PRECIO** cada vez que baje de ese precio (y desde ahí, solo si baja todavía más). Se mira cada 30 minutos (`config.json → vigilar → cada_min`).

El precio sale de la leyenda de la gráfica gratuita de Keepa, leída con OCR. Amazon bloquea a GitHub, así que no se puede leer directamente de Amazon. Se compara el más barato entre «vendido por Amazon» y «nuevo» (otros vendedores), y el aviso dice cuál es. Keepa no actualiza todos los productos al minuto, así que una bajada puede tardar algo en verse.

### Desde Telegram, sin tocar ficheros

Escribe en el grupo (o al bot por privado, si eres administradora del grupo):

| Comando | Qué hace |
|---|---|
| `/vigilar enlace-de-Amazon nombre` | Lo vigila. Vale cualquier enlace de Amazon, también los cortos de la app (`link.amazon`, `amzn.eu`). El nombre es opcional. |
| `/lista` | Lo que se está vigilando, numerado, con su precio de referencia. |
| `/dejar 2` | Deja de vigilar el número 2 de la lista. También vale el enlace. |
| `/ayuda` | La lista de comandos. |

Por privado basta con mandarle el enlace. Lo que añades o quitas así se guarda con el estado del radar. `vigilar.txt` sigue funcionando igual.

### Con tu cuenta de Keepa (más fiable que leer la gráfica)

Keepa es gratis para compradores y puede mandar tus alertas de precio a un **feed RSS**. El radar lo lee y las publica en el grupo (🔔 *Tu seguimiento de Keepa*, con tu botón de Amazon). Los pasos:

1. Crea una cuenta gratuita en keepa.com.
2. En la página de un producto de Keepa (o desde su app), pulsa **Seguir producto** y pon el precio que quieres.
3. En los ajustes de notificaciones de Keepa, activa **RSS** y copia la dirección del feed.
4. En GitHub → **Settings → Secrets and variables → Actions → New repository secret**, crea `KEEPA_RSS` y pega esa dirección.

La primera lectura del feed se guarda sin avisar; a partir de ahí llega cada alerta nueva. No pegues la dirección en ningún sitio público: es personal.

---

## 💾 Radar €/TB (todo el almacenamiento de Amazon)

Una vez por hora el radar lee storagediskprices.com/es: todos los discos duros, SSD, NVMe y microSD de Amazon.es, con su precio y su €/TB.

- **Qué vigila:** solo discos de verdad. Quedan fuera carcasas, cajas, NAS, cintas, artículos usados o reacondicionados y SAS, y la capacidad del título tiene que cuadrar.
- **Cuándo avisa:** cuando un disco baja al menos un **15 %** respecto a su precio de los últimos días **y** marca su precio más bajo desde que se vigila. Llega como *🏷️ −XX % · Radar €/TB*.
- **Arranque:** necesita **3 días** de historial antes de avisar. Así no confunde una subida pasajera con una bajada.
- **Sin repetidos:** no repite el mismo disco si ya se avisó hace poco, venga de donde venga.

Todos los avisos de discos llevan ahora el **precio por TB** (💾 49,50 €/TB), también los de Chollometro. Solo sale en **discos sueltos**: si el disco va dentro de un portátil, un ordenador o una consola («ROG Ally 512GB SSD», «PS5 Slim 1TB»), no se calcula. Los discos *para* consola («NVMe para PS5», «Game Drive para Xbox», las tarjetas de expansión de Xbox) sí lo llevan.

Las categorías de portátiles y de PC de sobremesa no admiten títulos con palabras de disco suelto (disco duro, externo, interno, SATA, PCIe, 2280, «7400 MB/s»…). Así un «WD Elements Disco Duro Externo **Portátil**» es solo un disco y avisa a 200°, no a los 500° de los portátiles.

Se ajusta en `config.json` → `radar_eurtb`: `bajada_minima`, `dias_minimos`, `precio_minimo`, `max_avisos_por_ronda` y `activo: false` para apagarlo.

**Si la web se queda parada:** el radar cuenta cuántos precios cambian en cada lectura. Si en `dias_sin_cambios_aviso` días (3) no cambia ninguno, avisa una vez por semana en el grupo de que el radar €/TB no puede detectar bajadas. En noviembre de 2026 pasó así: storagediskprices.com/es decía «Actualizado hace 1 hora», pero ninguno de sus discos de Amazon.es cambió de precio en 8 días.

## ⚠️ Errores de precio

- **La marca.** Un aviso lleva **⚠️ ¿ERROR DE PRECIO?** si el título lo dice («error de precio», «posible error»…) o si el precio es la mitad, o menos, del mejor chollo anterior del producto (según PrecioReal).
- **Vía rápida.** Los errores de precio de tus categorías avisan desde **100°** en vez de 200°, porque suelen durar minutos. Los gratis no entran en la vía rápida, ni las categorías con un mínimo propio más alto que el general (los portátiles esperan a sus 500°).
  - Para quitarla: `config.json` → `errores_de_precio` → `via_rapida: false`.
  - Para cambiar el mínimo: `grados_minimos`.
- **Búsqueda propia.** El radar busca también «error de precio» en Chollometro.

## 🔎 Mensaje para comprobar (con revisión de IA)

Debajo de cada aviso de Chollometro (o de HardZone y Ofertitas), el bot manda **otro mensaje aparte**, como respuesta al aviso y sin sonido. Lleva:

- **El botón** «🔥 Ver en Chollometro» (o «📰 Ver en HardZone»), los grados, los comentarios y, si lo dice la oferta, desde qué país se envía.
- **🤖 Revisión con IA**, si hay IA configurada:
  - 📝 qué es, con sus datos clave;
  - ✅ las condiciones para tener ese precio (cupón, Prime, recogida…);
  - ⚠️ las pegas (envío desde otro país, vendedor externo, reacondicionado, versión importada…);
  - 💡 si el precio es bueno (si va en el aviso, aquí no se repite);
  - 🤔 si el producto no parece de su categoría.

  La IA solo usa los datos de la oferta y la descripción de quien la subió, y puede equivocarse. Es para comprobar antes de compartir.

**Al reenviar el aviso, este mensaje no va**, así que en tu grupo no aparece Chollometro. Si la IA falla o tarda, todo sale igual, sin la revisión.

**En el aviso que reenvías (desde el 16-dic-2026)** van también, porque interesan a tu canal:

```
📊 PrecioReal: habitual 16,12 € (este, 25 % menos) · mínimo 12,04 € el 16 dic 2026 🏆
🤖💡 Iguala el mínimo de los últimos 20 meses y está un 25 % por debajo del habitual (16,12 €).
```

- El 📊 sale si PrecioReal encontró el producto **sin dudas**. Si lo encontró por nombre sin saber el color, o por una referencia que no sale en el título, las dos líneas se quedan en «Para comprobar», con su nota, para que lo mires antes.
- El 🤖💡 es la frase de la IA sobre el precio (se le pide que hable solo del precio). No va si dice que no hay datos o si sale en inglés.
- 🏆 si el precio iguala o bate el mínimo de PrecioReal.
- Si con ellas el texto ya no cabe debajo de la foto (1024 caracteres), se quita primero el 💡 y luego el 📊: el aviso nunca se queda sin foto por esto.
- Para eso, PrecioReal y la IA se preguntan **antes** de mandar el aviso. La IA tarda 1-2 s; si algún servicio se cuelga, se le esperan como mucho 30 s (`ia` → `espera_max_antes_del_aviso`).

**IA que usa** (`config.json` → `ia`, la misma de radar-scene; actualizado el 7-dic-2026):

1. **FreeLLMAPI por la pasarela super-ia** (modelo `freellm`), si existen los secretos `SUPER_IA_URL` y `SUPER_IA_KEY`. Detrás hay varios modelos gratis (Groq, NVIDIA, OpenRouter, Cloudflare, Z.ai) y FreeLLMAPI elige el que mejor responde.
2. **Groq**, `openai/gpt-oss-20b` (y `openai/gpt-oss-120b` si se queda sin cupo), si existe `GROQ_API_KEY`.
3. **OpenRouter**, si existe `OPENROUTER_API_KEY`.

**Siempre en castellano:** si una IA contesta en inglés, se descarta y se pide a la siguiente; las condiciones o avisos sueltos en inglés no se copian.

**Límites:**
- Como mucho 4 llamadas y 95 s por ronda.
- Tras 3 fallos seguidos descansa 30 minutos.
- Si un servicio tarda, no conecta o rechaza la clave, en esa ronda no se le vuelve a esperar.

**Para activarla**, crea en este repositorio los secretos **`SUPER_IA_URL`** y **`SUPER_IA_KEY`** con los **mismos valores que en radar-scene** (GitHub no deja ver un secreto ya guardado: la URL es la de tu Funnel, `https://super-ia.…ts.net`, y la clave es la línea `GH_ACTIONS_KEY` del `.env` de la LXC): GitHub → Ofertas → *Settings* → *Secrets and variables* → *Actions* → *New repository secret*. Opcional, de respaldo: `GROQ_API_KEY` (la misma de radar-scene). Sin secretos, el mensaje sale con el botón y sin IA.

> La clave de la pasarela tiene un tope de 300 peticiones al día **entre los dos bots**. Este usa como mucho una por aviso (unos 15-25 al día), así que sobra.

**Para apagar el mensaje:** `config.json` → `comprobar` → `activo: false`. **Para apagar solo la IA:** `ia` → `activa: false`.

### 📊 PrecioReal para la IA

Antes de la revisión, el bot pregunta al **conector para asistentes de PrecioReal** (`https://precioreal.com/mcp`), el mismo que usan sus complementos de ChatGPT y Claude. Es de solo lectura y no pide cuenta. Pregunta siempre por **la misma variante** (capacidad, disipador, color si el título lo dice) y **producto nuevo**:

1. **Por el enlace de la tienda** (en Amazon España, el enlace limpio por ASIN, sin tu etiqueta).
2. **Por nombre**, si PrecioReal no reconoce el enlace. Solo se acepta si la marca y el modelo coinciden de verdad: un «990 PRO» no se compara con un «990 EVO», ni unos «AirPods Pro 3» con unos «AirPods 3». Con lotes, packs y combos («+») no se busca por nombre.

Con lo que encuentra:

- **📊 PrecioReal:** el precio habitual de los últimos 90 días (y cuánto más barato o más caro está este chollo) y el mínimo de 2 años con su fecha.
- **⚠️ Más barato en…** u **✅ Ninguna otra tienda lo tiene más barato**, con el envío si se conoce.
- **El botón «📊 Historial en PrecioReal»** con su ficha.
- **La IA** recibe esos datos y los usa primero para su 💡 veredicto.
- El 📊 y el 💡 van en el aviso que reenvías si no hay dudas (ver arriba); lo demás, en «Para comprobar».

Si se encontró por nombre (o el color no está claro), el mensaje dice con qué producto ha comparado, para que lo compruebes.

**Lo que nunca hace:**
- usar los enlaces de PrecioReal a las tiendas, porque llevan su afiliación (tus avisos siguen con tus enlaces);
- guardar su código de comparación;
- consultar reacondicionados o usados, porque su historial es de producto nuevo;
- retrasar mucho un aviso: tarda 1-3 s y tiene su propio tope de tiempo por ronda.

**Límites:** 6 productos y 45 s por ronda. Si no responde, en esa ronda no se le vuelve a esperar y el mensaje sale igual, sin estos datos.

Se ajusta en `config.json` → `precioreal` → `conector`: `activo: false` para apagarlo, `max_productos_ronda`, `segundos_ronda` y `timeout`. El modo **diagnostico** lo prueba con 4 chollos reales del listado (solo en el log).

## 🗑️ Tus publicaciones a mano: aviso para borrarlas

Lo que publicas tú a mano en la comunidad (Cacharrear con Juan - Comunidad) también se puede vigilar: si el producto **sube de precio o se agota**, el bot te avisa en su grupo para que borres la publicación.

```
🗑️ Bórrala: ya no está a ese precio
Samsung 990 PRO 2TB NVMe M.2
La publicaste a 149,99 € · ahora 179,99 € (PrecioReal)
[👉 Abrir la publicación]
```

**Cómo dársela** (en el grupo del bot):

1. **Reenvíale la publicación.** Funciona siempre. Te contesta al momento con lo que ha entendido (producto y precio) y si sigue a ese precio. Cuando toque borrarla, te contesta a ese reenvío.
2. **Pega su enlace** (`https://t.me/CacharrearconJuan/8478`). Solo si el bot está en la comunidad: la API de Telegram no deja a un bot leer un grupo en el que no está.
3. **Solas:** si añades el bot **como administrador de la comunidad** (no hace falta darle ningún permiso), vigila todo lo que publiques con un enlace de tienda y un precio, y te manda un 👀 sin sonido con lo que ha entendido. Las que reenvías de los avisos del radar no cuentan (esas ya se marcan con ❌ cuando caducan).

**Qué entiende de la publicación:** el primer enlace de tienda (también los escondidos tras una palabra, los botones y los cortos tipo `amzn.to`) y el precio del chollo: no el tachado, ni el de «antes», ni cupones, envíos o «ya estuvo a». Si hay «💶», manda ese; con «de 40 € a 25 €», el segundo.

**De dónde saca el precio de ahora:** de PrecioReal (la oferta exacta de ese enlace, con su stock) y, en Amazon, si PrecioReal no la tiene, de la gráfica de Keepa.

**Contra avisos falsos:**
- Con PrecioReal basta una lectura; con Keepa (se lee de una imagen), hacen falta dos seguidas.
- Solo avisa si esa fuente ya vio el precio que publicaste, o si la publicación tiene más de 12 horas (al principio la fuente puede ir con retraso).
- Un 2 % de margen (`tolerancia_pct`).
- Antes de avisar mira si la publicación sigue ahí: si ya la borraste, no dice nada.

**Cada cuánto:** cada 30 minutos (`cada_min`), como mucho 5 por ronda, durante 7 días (`dias`). Avisa una vez y deja de vigilarla. `/lista` enseña las que vigila. Si no puede ver el precio en esa tienda (por ejemplo, enlaces de AliExpress), te lo dice y la deja.

**Privacidad:** de la comunidad solo mira tus publicaciones (las de los administradores del grupo del bot); los mensajes de los demás ni se leen ni se guardan. En el estado (que es público) solo quedan el enlace de la tienda sin etiqueta, el precio, el título y el número de la publicación; nunca quién escribe.

Se ajusta en `config.json` → `publicaciones` (`activo: false` para apagarlo).

## Sin avisos repetidos por culpa de Telegram

- **Foto:** el bot descarga la foto del artículo y la sube él mismo. Antes le pasaba el enlace a Telegram, que tenía que descargarla de la web de la tienda; si esa web iba lenta, Telegram no contestaba a tiempo, el bot creía que había fallado y mandaba el aviso otra vez.
- **Si Telegram no contesta a tiempo:** antes de reintentar, el bot comprueba si el aviso llegó de todas formas. Lo hace mirando si alguno de los mensajes posteriores al último que mandó tiene ya exactamente los mismos botones. Si es así, no lo repite.
- **Último mensaje:** el número del último mensaje que mandó el bot se guarda en el estado (`ultimo_msg_id`).

## Avisos que caducan

Cuando una oferta de la que ya se avisó deja de estar disponible, el mensaje del grupo cambia a **❌ YA NO ESTÁ DISPONIBLE**. Funciona con las ofertas de Chollometro y con las de las fuentes extra, durante 3 días. Los botones se mantienen. Los mensajes que ya hayas reenviado a otro grupo no cambian.

## Resumen semanal

Los domingos a las 20:00 llega **📊 Resumen de la semana**: número de avisos por categoría, los 5 más votados y los discos con mejor precio por TB. Se cambia en `config.json` → `resumen_semanal` (día: 0 = lunes … 6 = domingo).

---

## Que se ejecute solo de verdad (cron-job.org)

La programación de GitHub (`schedule`) a veces tarda horas en arrancar en repositorios nuevos, y en horas punta se salta ejecuciones. Para que vaya como un reloj, lánzalo cada 10 minutos desde **cron-job.org**:

1. **Token de GitHub:** avatar → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
   - Nombre: `radar-chollos` · Caducidad: la que quieras (p. ej. 1 año).
   - **Repository access → Only select repositories → `Ofertas`**.
   - **Permissions → Repository permissions → Actions: Read and write**. Nada más.
   - **Generate token** y cópialo (`github_pat_…`).
2. **cron-job.org → Create cronjob:**
   - URL: `https://api.github.com/repos/cacharrearconjuan/Ofertas/actions/workflows/radar.yml/dispatches`
   - Horario: **cada 10 minutos**.
   - Pestaña **Advanced**:
     - Request method: **POST**
     - Headers:
       - `Authorization` → `Bearer github_pat_…`
       - `Accept` → `application/vnd.github+json`
       - `X-GitHub-Api-Version` → `2022-11-28`
     - Request body: `{"ref":"main","inputs":{"modo":"ronda"}}`
   - Guarda y pulsa **Test run**: la respuesta correcta es **204** y en GitHub → Actions aparece una ejecución nueva.

Si además GitHub se pone a lanzarlo por su cuenta, no pasa nada: las ejecuciones van una detrás de otra y nunca avisan dos veces de la misma oferta.

---

## Plan B: en un servidor de casa
Si Chollometro bloquea a GitHub, el mismo script funciona en cualquier Linux con Python 3.9+, sin instalar nada. Solo hace conexiones de salida, así que el CG-NAT no molesta:

```bash
git clone https://github.com/cacharrearconjuan/Ofertas /opt/radar
cat > /opt/radar/.env <<'EOF'
TELEGRAM_TOKEN=7123456789:AAH...
TELEGRAM_CHAT_ID=-100...
EOF
chmod 600 /opt/radar/.env
cd /opt/radar && set -a && . ./.env && set +a && python3 radar.py --prueba
( crontab -l 2>/dev/null; echo '*/10 * * * * cd /opt/radar && git pull -q; set -a && . ./.env && set +a && python3 radar.py >> radar.log 2>&1' ) | crontab -
```
Con `git pull` en el cron, lo que cambies en `palabras.txt` desde GitHub también llega al servidor. Si lo pasas a casa, desactiva la tarea en GitHub (**Actions → Radar de chollos → ⋯ → Disable workflow**) para no recibir avisos repetidos.

---

## Cosas a saber
- GitHub puede retrasar las ejecuciones programadas unos minutos.
- En repositorios públicos, GitHub desactiva las tareas programadas tras 60 días sin actividad. Cada ronda publica en `gh-pages`, que en principio cuenta como actividad. Si se desactivara, se reactiva con un clic en **Actions**.
- Si en unas 2 horas no consigue leer Chollometro, el bot manda **un** aviso al grupo (como mucho uno al día).
- Usa las fuentes públicas de Chollometro con moderación. No bajes la frecuencia de 10 minutos.
- Si GitHub falla al recuperar el estado de la ronda anterior, esa ronda se para (sale en rojo en **Actions**) en vez de empezar de cero. Así no se repiten avisos ni el mensaje de «Radar en marcha». La siguiente ronda sigue con normalidad.
- Justo antes de avisar, el bot vuelve a abrir la oferta en Chollometro. Si ya ha caducado, no avisa.
- Los discos, SSD y tarjetas (microSD, «Game Drive»…) nunca se toman por juegos, aunque Chollometro los meta en el grupo de videojuegos.
- En la categoría de discos, palabras como «iPad», «MacBook», «tablet» o «cámara» solo descartan la oferta si son el producto, no cuando son compatibles. «Disco duro externo para PC, Mac, iPad» entra; «Tablet de 128GB» no.
