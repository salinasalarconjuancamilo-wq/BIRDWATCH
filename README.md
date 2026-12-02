# BirdWatch · San Antonio del Tequendama

> **«Cada ave cuenta, cada observación importa»**

Aplicativo web **híbrido (celular y computador)** para identificar las aves de
San Antonio del Tequendama (Cundinamarca, Colombia) **por su canto** y construir
una **comunidad de observación ciudadana**.

- Identificación con **BirdNET** (Laboratorio de Ornitología de Cornell).
- Registro de **avistamientos** con ubicación, especie, foto y notas.
- **Mapa interactivo** con **Leaflet + OpenStreetMap** (gratis, ligero, sin APIs de pago) que muestra
  únicamente **Parque Nacional Natural Chicaque**, **Zoológico Santa Cruz** y **Reserva Natural Kendama**.
- **Centro de ayuda**, **contacto** y **código de conducta**. Estadísticas, noticias y la sección del
  aliado permanecen **desactivadas** hasta que haya información real.
- El convenio con **6:B Colombia — red de observadores** todavía no existe; no se muestra públicamente.

---

## 1. Roles

| Rol | Qué puede hacer |
|-----|-----------------|
| **Acceso público** | Ver la portada informativa, el selector y las páginas de los parques, el mapa, los avistamientos aprobados, la ayuda y la conducta. No requiere login. Las secciones desactivadas no son públicas. |
| **Usuario** | Todo lo anterior + registrar avistamientos, comentar y validar información. Puede crear su cuenta en `/registrarse/`. |
| **Administrador** (`is_staff`/`is_superuser`) | Todo lo anterior + aprobar contenido, controlar registros y gestionar lugares, secciones y noticias desde `/contenido/admin/` y `/admin/`. |
| **Superadministrador** (`is_superuser`) | Todo lo anterior + editar el **carrusel de aves** (`/carrusel/`) y el **carrusel de fotos de cada parque** (`/contenido/admin/parques/`). |

El acceso se hace con **correo electrónico y contraseña**. Después de sembrar, el superadministrador
usa el correo `user@birdwatch.local`; la clave inicial se toma de `BIRDWATCH_ADMIN_PASSWORD`
(valor por defecto solo para el entorno local).

---

## 2. Módulos

| Módulo | Ruta | Descripción |
|--------|------|-------------|
| Portada | `/` | Portada informativa pública, carrusel de aves, visión y misión. Las demás secciones aparecen solo si están activas. |
| **Parques** | `/parques/` | **Selector de parques: es la página que se abre al pulsar el logo.** |
| **Página de un parque** | `/parques/<slug>/` | Página personalizada: portada, eslogan, descripción, carrusel de fotos y avistamientos del lugar. |
| Portada alterna | `/portada/` | Vista histórica de la app `aves` (se conserva por compatibilidad). |
| Identificador | `/identificar/` | Micrófono → WAV → BirdNET → especies con % de confianza. |
| Avistamientos | `/avistamientos/` | Listado con filtros por zona, especie y texto. |
| Registrar | `/avistamientos/nuevo/` | Formulario sencillo con especie, fecha, lugar, zona, coordenadas, foto y notas. |
| Ficha | `/avistamientos/<id>/` | Detalle, comentarios y validaciones. |
| Por aprobar | `/avistamientos/pendientes/` | Cola de revisión del administrador. |
| Mapa | `/mapa/` | Leaflet + OpenStreetMap solo con los 3 lugares de observación. |
| Datos del mapa | `/mapa/datos/` | JSON con los lugares (útil para integraciones). |
| Estadísticas | `/estadisticas/` | Desactivada por defecto; el administrador puede activarla desde el panel de contenido. |
| Noticias | `/noticias/` | Desactivada por defecto; no hay contenido publicado aún. |
| Ayuda | `/ayuda/` | Preguntas frecuentes + guía para identificar aves. |
| Contacto | `/contacto/` | Formulario de mensajes; los guarda en la base de datos. |
| Conducta | `/conducta/` | Normas para respetar a las aves y su hábitat. |
| Registrarse | `/registrarse/` | Alta pública de usuarios con correo y contraseña. |
| Recuperar clave | `/recuperar/` | Envía un código de 6 dígitos por correo y permite crear una nueva clave. |
| Panel de contenido | `/contenido/admin/` | Agregar/editar/eliminar parques, secciones y noticias; activar o desactivar secciones. |
| **Carrusel de parques** | `/contenido/admin/parques/` | **Solo superadministrador:** fotos de cada parque (subir, ordenar, ocultar, eliminar). |
| Carrusel de aves | `/carrusel/` | Solo superadministrador: edita el carrusel de la portada. |
| Admin | `/admin/` | Usuarios, contenido y registros. |

---

## 3. Inicio rápido

Requisitos: **Python 3.12 o superior** y **PostgreSQL** (servicio local en el puerto 5432).
BirdWatch funciona **únicamente con PostgreSQL**; no hay modo SQLite ni
`DB_ENGINE`.

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py preparar
.venv\Scripts\python.exe manage.py runserver
```

> Si ya tienes un entorno virtual creado (`env` o `.venv`), actívalo y usa
> `python manage.py ...`. No hace falta ningún script `.bat`.

La aplicación queda en <http://localhost:3000>.

- `preparar` aplica las migraciones y siembra los datos iniciales (usuarios, aves,
  parques del mapa, secciones, noticias y preguntas). Es **idempotente**.
- `runserver` inicia **Django en el puerto 3000 y BirdNET en el 8080 automáticamente**.
  La primera identificación descarga el modelo V2.4 (unos 56 MB) y puede tardar
  un par de minutos. Si quieres arrancar solo la web:
  `python manage.py runserver --sin-birdnet`.

### Base de datos PostgreSQL

La conexión por defecto es `postgres://birdwatch:birdwatch@localhost:5432/birdwatch`.
Si es la primera vez en el equipo, crea el usuario y la base desde `psql` como superusuario:

```sql
CREATE ROLE birdwatch LOGIN PASSWORD 'birdwatch' CREATEDB;
CREATE DATABASE birdwatch OWNER birdwatch;
```

> `CREATEDB` solo es necesario para ejecutar `manage.py test` (Django crea una
> base temporal). Si no quieres darlo, ejecuta las pruebas como `postgres`.

Para usar otra base o servidor define `DATABASE_URL` (solo se aceptan URLs
`postgres://` o `postgresql://`; cualquier otro motor detiene el arranque con un
error claro):

```bat
set DATABASE_URL=postgres://usuario:clave@servidor:5432/basedatos
```

Problemas típicos:

| Error | Solución |
|---|---|
| `connection refused` | Inicia el servicio `postgresql-x64-18` y confirma el puerto 5432. |
| `password authentication failed` | Revisa usuario, clave y nombre de la base en `DATABASE_URL`. |
| `permission denied to create database` | Ejecuta `ALTER ROLE birdwatch CREATEDB;` como `postgres`. |
| `DATABASE_URL debe ser una URL de PostgreSQL` | Usa `postgres://…` o `postgresql://…`; no se admite SQLite. |

Los datos que siembra `preparar`:

- `sembrar`: superusuario, usuario de prueba y 9 aves del carrusel (acceso por correo).
- `loaddata`: catálogo de aves de la comunidad.
- `sembrar_comunidad`: especies, avistamientos, los 3 lugares del mapa, 5 secciones
  (solo «mapa» y «ayuda» activas), noticias y preguntas frecuentes.

---

## 4. Cómo se usa

### 4.1 Iniciar

- **Opción recomendada:** `python manage.py runserver` (levanta web + BirdNET).
- Antes de arrancar, comprueba que el servicio de PostgreSQL esté activo y que
  `DATABASE_URL` (o la conexión por defecto) sea correcta.

La web queda en <http://localhost:3000> y BirdNET en el puerto 8080.
Para detener todo: `Ctrl+C` en la consola de `runserver`.

> **Si la página se ve sin estilos** (texto suelto, sin colores ni carrusel) es
> porque se está usando un servidor distinto de `runserver` con `DEBUG=0`.
> `python manage.py runserver` sirve automáticamente `estaticos/` y `medios/`
> aunque `DEBUG` esté desactivado; los cambios de CSS/JS se ven al recargar.
> Si aun así falla, limpia la caché del navegador o prueba en una ventana
> incógnito.

> Si prefieres arrancar los servicios por separado:
>
> ```
> .venv\Scripts\python.exe servidor_birdnet.py --host 127.0.0.1 --port 8080
> .venv\Scripts\python.exe manage.py runserver 0.0.0.0:3000 --noreload
> ```

### 4.2 Entrar, registrarse y recuperar la clave

- **Iniciar sesión** (`/entrar/`): campos **Correo electrónico** y **Contraseña**.
  El correo es el identificador de acceso; el `username` interno se genera desde el nombre.
- Las contraseñas nuevas aceptan de **8 a 128 caracteres** (registro, `/cuenta/` y
  recuperación); en el ingreso solo se limita el máximo para que una clave corta
  incorrecta siga contando como intento fallido. El tope se aplica en el servidor
  y en el navegador.
- **¿No tienes cuenta?** → `/registrarse/` crea un Usuario (no administrador).
- **¿Ya tienes cuenta?** → `/entrar/` desde el formulario de registro.
- **Cambiar nombre o correo** → `/cuenta/` (pide la contraseña actual). El `username`
  se recalcula a partir del nombre; el correo se puede cambiar sin perder la sesión.
- **¿Olvidaste tu contraseña?** → `/recuperar/` envía un código de 6 dígitos al correo,
  se valida en `/recuperar/verificar/` y se guarda la nueva clave en `/recuperar/nueva-clave/`.

El código vale 15 minutos y se puede usar una sola vez. Cambiar la clave también
levanta el bloqueo por intentos fallidos y permite entrar con la nueva contraseña.

En desarrollo (sin SMTP) el correo se imprime en la consola de Django y, para que
el flujo se pueda probar sin leer la consola, **el código se muestra en la pantalla
de verificación** (`/recuperar/verificar/`) bajo el aviso «Modo local». Con SMTP
configurado el código nunca se muestra en la web: solo llega al correo.

> Las cuentas sembradas con correos `@birdwatch.local` no son enrutables por SMTP.
> Si vas a configurar envío real, cambia primero el correo en **Mi cuenta** (`/cuenta/`).

Para enviar el correo de verdad, crea el archivo `.env` (puedes copiar
`.env.example`) y completa los datos de tu proveedor. No hace falta reiniciar
nada más: `settings.py` lee `.env` automáticamente.

**Gmail** (lo más común):

1. Activa la **verificación en dos pasos** en tu cuenta de Google.
2. Entra a <https://myaccount.google.com/apppasswords>.
3. Crea una **Contraseña de aplicación** (16 caracteres) y cópiala.
4. En `.env` descomenta y completa:

```dotenv
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=1
EMAIL_USE_SSL=0
EMAIL_HOST_USER=tucorreo@gmail.com
EMAIL_HOST_PASSWORD=abcdabcdabcdabcd
EMAIL_FROM=BirdWatch <tucorreo@gmail.com>
```

**Outlook / Hotmail**:

```dotenv
EMAIL_HOST=smtp-mail.outlook.com
EMAIL_PORT=587
EMAIL_USE_TLS=1
EMAIL_HOST_USER=tucorreo@outlook.com
EMAIL_HOST_PASSWORD=tu_clave_de_aplicacion
EMAIL_FROM=BirdWatch <tucorreo@outlook.com>
```

> Si tu proveedor usa el puerto **465**, configura `EMAIL_USE_SSL=1` y
> `EMAIL_USE_TLS=0`.

Para comprobar que todo funciona antes de probar la web:

```bat
python manage.py probar_correo tu_correo_personal@gmail.com
```

Debe llegar un mensaje de «Prueba de correo de BirdWatch». Si falla, el comando
muestra el error exacto de SMTP.

> **Atajo:** `python manage.py configurar_correo` pregunta el proveedor, tu correo
> y la contraseña de aplicación, escribe solo el `.env` y envía la prueba. Si el
> envío falla, no guarda nada y explica el motivo.

> Las cuentas sembradas con correos `@birdwatch.local` no son enrutables por SMTP.
> Si vas a configurar envío real, cambia primero el correo en **Mi cuenta** (`/cuenta/`).

### 4.3 Identificar un ave

1. Pulsa el botón **«Identificar un ave por su canto»** (o entra a `/identificar/`).
2. Pulsa **Grabar** y acepta el permiso del micrófono.
3. Acerca el equipo al canto y graba entre 3 y 15 segundos.
4. Aparecen las especies probables con su confianza y se guarda la detección.

BirdNET descarta voces humanas, motores e insectos y exige **≥ 20 % de confianza**.

### 4.4 Participar en la comunidad

1. Entra a **Avistamientos** → **Registrar avistamiento**.
2. Elige la especie, la fecha y el lugar, y **escribe la zona del parque con tus palabras**
   (campo libre; las zonas que reportes aparecen después en el filtro del listado).
3. Añade coordenadas (opcional) y una foto. El **mapa público ya no muestra avistamientos**:
   solo los lugares de observación gestionados por el administrador.
4. Un administrador aprueba el registro; después puede comentarse y validarse.

### 4.5 Detener

Pulsa `Ctrl+C` en la consola de `runserver`. El comando personalizado cierra
también el proceso de BirdNET que haya iniciado.

---

## 5. Desde el celular

1. Conectado a la misma Wi-Fi, abre `http://IP-DEL-COMPUTADOR:3000` (`ipconfig`).
2. El navegador solo permite el micrófono en **HTTPS** o en `localhost`; para grabar
   desde el celular hay que servir con HTTPS.
3. El diseño es responsivo: menú, carrusel, formularios, mapa y tablas se adaptan al teléfono.

---

## 6. Estructura del proyecto

```
birdwatch/                 Configuración (settings, urls, context processors)
  settings.py              Apps, BD, correo/SMTP, idioma, MEDIA, redes
  urls.py                  Todas las rutas del sitio
  context_processors.py    Frase, redes y secciones activas en las plantillas
core/                      Identificación por canto, acceso y carrusel de aves
  birdnet.py               Cliente BirdNET, umbral 20 %, filtros anti-ruido
  traducciones.py          Inglés → español
  models.py                Ave, Deteccion y CodigoRecuperacion
  forms.py / views.py      Login, registro, recuperación, identificar, analizar
  urls.py                  Rutas de acceso y del carrusel
  permisos.py              Decoradores de roles (Usuario / Administrador / Superadmin)
  data/aves.json           Aves del carrusel
  management/commands/     sembrar, preparar y runserver (arranca BirdNET solo)
aves/                      Catálogo y comunidad de avistamientos
  models.py                Ave, Avistamiento, Comentario, Validación
  forms.py / views.py / urls.py / admin.py
  estadisticas.py          Cálculo centralizado de destacados (el mapa ya no los usa)
  management/commands/sembrar_comunidad.py
contenido/                 Contenido dinámico, parques y panel de administración
  models.py                Noticia, PreguntaFrecuente, MensajeContacto,
                           LugarObservacion (página del parque) y FotoParque (carrusel)
  views.py / urls.py / forms.py / admin.py
plantillas/                TODAS las páginas HTML en un solo lugar
  base.html, inicio.html, login.html, registrarse.html, identificar.html…
  aves/                    Listado, formulario, ficha, mapa, estadísticas…
  contenido/               Noticias, ayuda, contacto, conducta, panel_admin,
                           parques.html, parque_detalle.html y el panel de fotos
  carrusel_admin.html      Panel del carrusel de aves
  carrusel_form.html       Alta y edición de aves del carrusel
estaticos/                 TODOS los archivos estáticos en un solo lugar
  css/estilos.css          Diseño principal (incluye parques)
  css/comunidad.css        Estilos de los módulos de comunidad
  js/mapa.js               Marcadores de lugares Leaflet desde JSON
  js/identificar.js        Micrófono y envío de audio
  js/carrusel.js           Carruseles de la portada y de cada parque
  img/logo.png             Logo redondo
medios/                    Fotos subidas (parques, avistamientos, noticias); no va a git
servidor_birdnet.py        Servidor HTTP del analizador (bottle, puerto 8080)
manage.py                  Comandos de Django (preparar, migrate, runserver…)
requirements.txt           Dependencias (Django, psycopg, BirdNET, Pillow…)
```

> La base de datos **siempre es PostgreSQL**; no se genera `db.sqlite3`.
> `medios/`, `estaticos-compilados/`, `.venv/` y `.env` están en `.gitignore`.

---

## 7. Mapa (Leaflet + OpenStreetMap)

No hay que pagar nada ni registrar API keys:

- CSS: `https://unpkg.com/leaflet@1.9.4/dist/leaflet.css`
- JS: `https://unpkg.com/leaflet@1.9.4/dist/leaflet.js`
- Teselas: `https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}` (Esri World Street Map, sin API key).
  No se usa CARTO: su endpoint público devuelve una imagen que dice «API KEY REQUIRED».

Los lugares se gestionan en `contenido/models.py::LugarObservacion` y se inyectan en la
plantilla con `json_script`. El administrador puede agregar, editar, eliminar, ocultar y
dar coordenadas a cada lugar desde `/contenido/admin/`.

Los **únicos** lugares sembrados son:

| Lugar | Ubicación | Coordenadas |
|-------|-----------|-------------|
| Parque Nacional Natural Chicaque | Soacha, Cundinamarca | 4.606944, -74.302778 |
| Zoológico Santa Cruz | San Andrés de Antonio | 4.583569, -74.332948 |
| Reserva Natural Kendama | Ubicación por definir | **sin coordenadas** (no se inventan) |

El mapa **ya no muestra avistamientos de aves**. Kendama se lista como «Ubicación por definir»
hasta que se confirme oficialmente. No se inventan parques adicionales.

---

## 8. Identificación por canto (detalles)

`ESPECIES_PERMITIDAS = []` → BirdNET identifica cualquier ave (~6.500 especies).
Para limitarlo a unas pocas, edita `core/birdnet.py`:

```python
ESPECIES_PERMITIDAS = [
    "Zonotrichia capensis_Rufous-collared Sparrow",  # chinigüe (copetón)
]
```

`FILTRAR_POR_REGION = False` → se consideran todas las especies. Si se activa,
BirdNET usa las coordenadas de San Antonio del Tequendama y reduce a ~480 especies.

Filtros anti-falsos-positivos:

1. `ETIQUETAS_NO_AVE`: descarta siempre humano, perro, motor, ruido, sirena, insectos, etc.
2. `CONFIANZA_MINIMA = 0.20`: solo se muestran coincidencias ≥ 20 %.

`core/traducciones.py` traduce al español las especies más comunes de Colombia.

---

## 9. Administrar el carrusel de la portada

Solo el superadministrador. Entra a `/carrusel/` (enlace **Carrusel** en la cabecera).

- **Añadir un ave** con foto (JPG/PNG ≤ 10 MB; se reduce a 1280 px).
- **Editar**, **ordenar** (▲ ▼), **ocultar/mostrar** y **eliminar**.
- **Eliminar parque**: desde `/contenido/admin/parques/` (apartado 10) hay un botón
  **Eliminar parque** en cada fila y en la página del carrusel. Borra también sus fotos.
- Los cambios se ven al instante en `/`.

También se puede gestionar desde `/admin/`, pero el panel Carrusel es el recomendado.

---

## 10. Parques: página propia y carrusel de fotos

Cada parque registrado tiene una página personalizada y su propio carrusel.

### 10.1 Cómo entra el visitante

1. El **logo** de la cabecera abre el **selector de parques** (`/parques/`).
2. También hay un enlace **Parques** en el menú principal.
3. Al elegir un parque se abre su página: `/parques/<slug>/` con portada, eslogan,
   descripción, carrusel de fotos y los avistamientos aprobados en ese lugar.

El carrusel se pausa al pasar el mouse, responde a las flechas del teclado y se puede
deslizar con el dedo en el celular.

### 10.2 Registrar un parque (Administrador)

En `/contenido/admin/` → **+ Agregar parque o lugar**. Los campos de la página son:

| Campo | Para qué sirve |
|-------|----------------|
| Nombre | Título de la página y base del `slug`. |
| Slug | Dirección `/parques/<slug>/`. Se genera solo; puedes cambiarlo. |
| Tipo | Parque natural, zoológico, reserva u otro. |
| Ubicación | Texto visible, p. ej. «Soacha, Cundinamarca». |
| Eslogan | Frase corta bajo el nombre. |
| Descripción | Texto de la página del parque. |
| Foto de portada | Imagen principal (opcional). Si no hay, se usa la primera foto del carrusel. |
| Color de acento | Color de la página en hexadecimal (selector de color). |
| Coordenadas | Para que aparezca en el mapa (opcional). |

Las fotos se reducen y comprimen solas (máximo 1600 px, JPG optimizado).

### 10.3 Editar el carrusel de un parque (solo superadministrador)

Entra a `/contenido/admin/parques/` (enlace **Parques admin** en la cabecera) y pulsa
**Fotos** en el parque que quieras. Desde ahí puedes:

- **Añadir foto** (JPG/PNG ≤ 10 MB) con título, descripción y posición.
- **Editar** los datos de la foto.
- **Ordenar** con ▲ ▼.
- **Ocultar/mostrar** una foto sin borrarla.
- **Eliminar** la foto (también borra el archivo de `medios/parques/`).

Para borrar el parque completo, pulsa **Eliminar parque** en el listado
`/contenido/admin/parques/` o en la cabecera de su carrusel de fotos. Pide
confirmación y elimina también la portada, las fotos y la página del parque.

Los cambios se ven de inmediato en la página pública del parque. El panel de fotos
también es accesible desde el botón **Editar carrusel** en la propia página del parque.

> Solo el superadministrador ve y usa estos botones; el resto de usuarios y los
> visitantes anónimos solo pueden ver las páginas.

---

## 11. Configuración avanzada

| Variable | Uso |
|----------|-----|
| `DATABASE_URL` | URL **obligatoriamente PostgreSQL**, p. ej. `postgres://usuario:clave@servidor:5432/birdwatch`. Si el esquema no es `postgres`/`postgresql`, la app no arranca. |
| `BIRDNET_URL` | URL del analizador (por defecto `http://localhost:8080`). |
| `BIRDWATCH_SIN_BIRDNET=1` | No inicia el subproceso BirdNET (solo la web). |
| `BIRDWATCH_ADMIN_PASSWORD` | Clave del superusuario sembrado (por defecto `1234` en local). |
| `BIRDWATCH_USUARIO_PASSWORD` | Clave del usuario de prueba sembrado (por defecto `clave1234`). |
| `INTENTOS_ACCESO_MAXIMOS` | Fallos de login antes del bloqueo (por defecto 3). |
| `BLOQUEO_ACCESO_MINUTOS` | Duración del bloqueo de cuenta (por defecto 15). |
| `CODIGO_RECUPERACION_MINUTOS` | Vigencia del código de recuperación (por defecto 15). |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Servidor SMTP. Al definir `EMAIL_HOST`, el backend SMTP se activa solo. |
| `EMAIL_USE_TLS` / `EMAIL_USE_SSL` | Seguridad del SMTP: TLS en 587 (por defecto) o SSL en 465. |
| `EMAIL_FROM` | Remitente visible, p. ej. `BirdWatch <tucorreo@gmail.com>`. |
| `EMAIL_BACKEND` | Solo si quieres forzar un backend distinto (consola, archivo, SMTP…). |
| `DJANGO_CSRF_ORIGINS` | Orígenes adicionales para HTTPS. |
| `DJANGO_SECRET_KEY` | Secreto obligatorio en producción (nunca el valor por defecto). |
| `DJANGO_DEBUG=1` | **Solo desarrollo local**. Por defecto es `0` (seguro). |
| `DJANGO_ALLOWED_HOSTS` | Hosts públicos permitidos, separados por comas. Por defecto solo localhost. |

### Seguridad y validaciones aplicadas (informe QA v4.0)

- `DEBUG` nace desactivado, `ALLOWED_HOSTS` es explícito y hay páginas propias
  para los errores 400, 403, 404 y 500 (`plantillas/400.html`, etc.). Para
  desarrollo local activa `DJANGO_DEBUG=1` de forma explícita.
- Los comentarios están limitados a 1000 caracteres (`maxlength` + `CharField`).
  Las cargas que superen `DATA_UPLOAD_MAX_MEMORY_SIZE` se capturan en la vista y
  en `birdwatch/middleware.py`, con un mensaje amigable en vez de una traza.
- El formulario de avistamiento exige campos obligatorios marcados con `*`,
  rechaza etiquetas HTML y cadenas de solo símbolos, limita longitudes, impide
  fechas futuras y valida la geocerca regional (latitud 4.0–5.2, longitud -75.0–-73.5).
- Un usuario no puede validar sus propios avistamientos (botón oculto y bloqueo en
  el backend).
- "Mi cuenta" rechaza dominios de correo no enrutables (`@localhost`, `.local`,
  IPs) y nombres reservados (`admin`, `administrador`, `soporte`, `birdwatch`, …).
- Las tarjetas y los comentarios contienen texto largo sin desbordarse; el pie usa
  *sticky footer* y el mapa restringe el encuadre (`minZoom`, `maxBounds`,
  `noWrap`) y cambia a OpenStreetMap si fallan las teselas de Esri.

Para verificar los cambios contra PostgreSQL (Django crea una base temporal
`test_birdwatch` y la borra al terminar):

```
set DJANGO_DEBUG=0
python manage.py test
```


Las redes sociales y la frase inspiradora se editan en un solo lugar:
`birdwatch/settings.py` (`REDES_SOCIALES`, `FRASE_INSPIRADORA`, `ALIADO`).

Comandos útiles:

```
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py preparar
.venv\Scripts\python.exe manage.py runserver
```

---

## 12. Notas técnicas

- El proyecto está atado a **PostgreSQL**: `settings.py` valida `DATABASE_URL`
  y rechaza cualquier otro motor. No se admite SQLite ni `DB_ENGINE`.
- `birdnet_analyzer` 2.4 ya no trae su módulo `server`; `servidor_birdnet.py`
  reimplementa la API con `bottle`.
- Si faltan los archivos V2.4 en la carpeta `checkpoints/V2.4` del paquete
  `birdnet_analyzer`, se descargan de un espejo público en Hugging Face; el
  dominio original (`tuc.cloud`) no siempre resuelve.
- El servidor BirdNET usa un solo hilo (configuración global no segura entre hilos).
- Las grabaciones del analizador van a `%TEMP%\birdwatch-subidas`.
- Las fotos subidas van a `medios/` (`avistamientos/`, `noticias/`, `parques/`).
- Leaflet y OpenStreetMap se cargan por CDN; no hay dependencias de pago.

---

## 13. Créditos

- **BirdNET** y el modelo GLOBAL 6K V2.4: Cornell Lab of Ornithology e
  Institut für Vogelforschung (CC BY-NC-SA 4.0).
- **Fotos de las aves**: Wikimedia Commons — Michael Gäbler (CC BY 3.0),
  Joseph C. Boone (CC BY-SA 4.0), Charles J. Sharp (CC BY-SA 4.0), Mike's
  Birds (CC BY-SA 2.0) y Félix Uribe (CC BY 2.0).
- **OpenStreetMap** y sus colaboradores (ODbL); **Leaflet** (BSD 2-Clause).
- **Django**, **Python**, **bottle**, **Pillow**, **PostgreSQL**: software libre.
