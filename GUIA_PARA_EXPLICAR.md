# Guía para explicar BirdWatch

Esta guía te ayuda a explicar el proyecto **BirdWatch** de forma clara y ordenada, como si conocieras cada parte del código.

---

## 1. Qué es el proyecto

**BirdWatch** es una aplicación web hecha con **Django (Python)** para San Antonio del Tequendama, Cundinamarca.

### Qué hace
- **Identifica aves por su canto**: el usuario graba audio en el navegador, el sistema lo envía a BirdNET y muestra las especies probables con porcentaje de confianza.
- **Guarda detecciones**: cada identificación se guarda en la base de datos para el historial del usuario.
- **Comunidad de avistamientos**: usuarios pueden registrar avistamientos con especie, lugar, zona, foto y notas; los administradores los aprueban.
- **Mapa y parques**: muestra lugares de observación (Chicaque, Zoológico Santa Cruz, Reserva Kendama) con Leaflet/OpenStreetMap.
- **Contenido informativo**: noticias, ayuda, contacto, conducta, parques y carrusel de aves.

### Idea clave para decirle al instructor
> “BirdWatch conecta un frontend que graba audio, un backend Django que valida y guarda datos, y un servicio local de BirdNET que analiza el sonido y devuelve qué ave puede ser”.

---

## 2. Cómo ejecutar el proyecto

**Requisito obligatorio:** PostgreSQL (no se admite SQLite). La conexión se toma
de `DATABASE_URL`; si no se define, usa
`postgres://birdwatch:birdwatch@localhost:5432/birdwatch`.

Si es la primera vez, crea la base y el usuario desde `psql`:

```sql
CREATE ROLE birdwatch LOGIN PASSWORD 'birdwatch' CREATEDB;
CREATE DATABASE birdwatch OWNER birdwatch;
```

Desde la carpeta del proyecto:

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py preparar
.venv\Scripts\python.exe manage.py runserver
```

- **Web Django**: http://localhost:3000
- **Servicio BirdNET**: http://127.0.0.1:8080

`runserver` está personalizado: además de levantar Django, inicia automáticamente
`servidor_birdnet.py` si el puerto 8080 está libre. Para arrancar solo la web:
`python manage.py runserver --sin-birdnet`.

> El `runserver` del proyecto también sirve `estaticos/` y `medios/` aunque
> `DEBUG=0`, para que la web se vea con estilos en local. En producción esos
> archivos los sirve el servidor web (Nginx/Apache), no Django.

> **Solo PostgreSQL:** `settings.py` valida que `DATABASE_URL` empiece por
> `postgres://` o `postgresql://`. Si se intenta otro motor, Django se detiene
> con `ImproperlyConfigured`. Ya no existe `DB_ENGINE` ni `db.sqlite3`.

### 2.1 Base de datos (solo PostgreSQL)

| Pieza | Qué hace |
|---|---|
| `birdwatch/settings.py` | Lee `DATABASE_URL` y construye `DATABASES` con `django.db.backends.postgresql`. |
| `core/management/commands/preparar.py` | Comprueba la conexión y, si falla, muestra las instrucciones para crear el rol y la base. |
| `core/views.py::estado` | Responde siempre `{"motor": "postgres", "postgres": true, ...}`. |
| `manage.py test` | Crea la base temporal `test_birdwatch` (el rol necesita `CREATEDB`). |

El valor por defecto es `postgres://birdwatch:birdwatch@localhost:5432/birdwatch`
y se puede cambiar sin tocar el código:

```bat
set DATABASE_URL=postgres://usuario:clave@servidor:5432/basedatos
```

### 2.2 Correo real (recuperación de contraseña)

Sin SMTP, el código de recuperación solo aparece en la consola y en la web
(modo local). Para que llegue de verdad al correo, crea un archivo `.env` en la
carpeta del proyecto (hay una plantilla en `.env.example`) y completa:

```dotenv
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=1
EMAIL_HOST_USER=tucorreo@gmail.com
EMAIL_HOST_PASSWORD=contraseña_de_aplicacion
EMAIL_FROM=BirdWatch <tucorreo@gmail.com>
```

- En Gmail hay que activar la verificación en dos pasos y crear una
  **Contraseña de aplicación** (<https://myaccount.google.com/apppasswords>).
- `settings.py` carga `.env` automáticamente y activa el backend SMTP en cuanto
  existe `EMAIL_HOST`.
- Con SMTP configurado, el código **nunca** se muestra en la web: solo llega al
  correo.
- Prueba rápida: `python manage.py probar_correo tu_correo@gmail.com`.
- Configuración guiada (recomendada): `python manage.py configurar_correo`.
  Pregunta proveedor, correo y contraseña de aplicación, escribe el `.env` y
  manda una prueba real; si falla, no guarda nada.

---

## 3. Estructura del proyecto (carpetas importantes)

| Carpeta/archivo | Para qué sirve |
|---|---|
| `manage.py` | Punto de entrada para comandos Django (`runserver`, `migrate`, `test`, `preparar`). |
| `birdwatch/` | Configuración del proyecto: `settings.py`, `urls.py`, `context_processors.py`. |
| `core/` | App principal: login, cuenta, identificación por canto, BirdNET, historial, carrusel. |
| `aves/` | Catálogo y comunidad: avistamientos, comentarios, validaciones, mapa, estadísticas. |
| `contenido/` | Contenido dinámico: parques/lugares, noticias, preguntas frecuentes, contacto, secciones. |
| `plantillas/` | HTML (templates Django). |
| `estaticos/` | CSS, JS, imágenes. |
| `medios/` | Archivos subidos por usuarios (fotos). |
| `servidor_birdnet.py` | Servidor HTTP que recibe audio y ejecuta el modelo BirdNET. |
| `requirements.txt` | Dependencias: Django, psycopg (PostgreSQL), BirdNET, Pillow, bottle, requests. |
| `DATABASE_URL` (variable de entorno) | Configuración de la conexión PostgreSQL; los archivos `.env` están ignorados por git. |

> **Repositorio limpio:** no se versionan archivos generados ni basura:
> `__pycache__/`, `*.pyc`, `.venv/`, `medios/`, `estaticos-compilados/`,
> `.env`, `*.log` y `*.wav` están en `.gitignore`. El proyecto tampoco incluye
> `db.sqlite3` porque la base siempre es PostgreSQL.

---

## 4. Flujo principal: identificar un ave por canto

Este es el flujo más importante para explicar.

### Paso a paso

1. **Usuario entra a `/identificar/`**  
   - Vista: `core/views.py -> identificar()`.
   - Muestra la plantilla `identificar.html` con el botón de grabar.

2. **El navegador graba audio**  
   - JS: `estaticos/js/identificar.js`.
   - Pide permiso al micrófono con `getUserMedia`.
   - Captura audio y lo convierte a **WAV mono 48 kHz** (formato que espera el analizador).

3. **JS envía el audio a Django**  
   - `fetch('/analizar/', { method: 'POST', body: FormData })`.
   - El campo del archivo se llama `audio`.

4. **Django valida y reenvía el audio**  
   - Vista: `core/views.py -> analizar()`.
   - Valida que exista archivo, que no sea muy grande (>25 MB) ni muy corto (<1000 bytes).
   - Llama a `analizar_audio()` de `core/birdnet.py`.

5. **Cliente BirdNET arma la petición**  
   - Archivo: `core/birdnet.py`.
   - Crea un `multipart/form-data` con:
     - `meta`: JSON con configuración (lat/lon, semana, umbral, cantidad de resultados, etc.).
     - `audio`: archivo WAV.
   - Hace POST a `http://localhost:8080/analyze`.

6. **Servidor BirdNET analiza**  
   - Archivo: `servidor_birdnet.py`.
   - Recibe `audio` y `meta`.
   - Configura `birdnet_analyzer`.
   - Descarga el modelo V2.4 si no existe localmente.
   - Analiza fragmentos de audio y calcula confianza por especie.
   - Devuelve JSON: `{"msg":"success","results":[["Etiqueta", confianza], ...]}`.

7. **Django interpreta y guarda**  
   - `core/birdnet.py` convierte etiquetas a datos legibles: nombre científico, nombre en inglés, nombre en español, confianza.
   - Filtra clases no-ave y confianzas bajas.
   - `core/views.py` guarda las detecciones válidas en el modelo `Deteccion`.

8. **JS muestra resultado e historial**  
   - Muestra tarjetas con especie y porcentaje.
   - Carga `/historial/` para mostrar detecciones anteriores.
   - Consulta `/estado/` para saber si BirdNET está activo.

### Diagrama simple

```text
Micrófono (navegador)
      │
      ▼
identificar.js  →  WAV
      │ POST /analizar/
      ▼
core/views.py (analizar)
      │ validar archivo
      ▼
core/birdnet.py (analizar_audio)
      │ POST /analyze (multipart)
      ▼
servidor_birdnet.py + birdnet_analyzer
      │ modelo TFLite
      ▼
Resultados [etiqueta, confianza]
      │
      ▼
Django filtra/guarda Deteccion
      │
      ▼
JSON al navegador → tarjetas + historial
```

---

## 5. Explicación archivo por archivo (los importantes)

## 5.1 `servidor_birdnet.py` — motor de análisis

Es un servidor HTTP pequeño con **Bottle**. No es Django; es el servicio que ejecuta BirdNET.

### Funciones principales

| Función | Qué hace |
|---|---|
| `ensure_modelo_local()` | Verifica si existen los archivos del modelo BirdNET V2.4; si faltan, los descarga desde Hugging Face. |
| `preparar_configuracion(meta)` | Configura `birdnet_analyzer`: modelo, etiquetas, sensibilidad, umbral, ubicación, lista de especies permitidas. |
| `analizar_archivo(ruta, modo)` | Analiza el audio por fragmentos, acumula puntajes, filtra por especie/umbral y devuelve lista ordenada por confianza. |
| `raiz()` | Endpoint `GET /`: responde que el servidor está activo. |
| `analizar()` | Endpoint `POST /analyze`: recibe audio+meta, guarda temporalmente, analiza, responde JSON y borra temporal si aplica. |
| `main()` | Lee argumentos (`--host`, `--port`, `--spath`) y arranca el servidor Bottle. |

### Qué decir del `meta`
`meta` es un JSON con opciones de análisis: nombre de archivo, latitud/longitud, semana, umbral, sensibilidad, solapamiento, modo promedio/máximo, número de resultados y lista de especies permitidas.

---

## 5.2 `core/birdnet.py` — cliente Django hacia BirdNET

Este archivo no analiza el audio directamente; **le pide el análisis** al servidor BirdNET.

### Constantes importantes

| Constante | Significado |
|---|---|
| `BIRDNET_URL` | URL del servicio BirdNET, por defecto `http://localhost:8080`. |
| `CONFIANZA_MINIMA` | 0.20; solo se aceptan detecciones con 20% o más. |
| `ETIQUETAS_NO_AVE` | Clases que no son aves (humano, motor, ruido, etc.) y se descartan siempre. |
| `FILTRAR_POR_REGION` | Si es `True`, limita por coordenadas de San Antonio; si es `False`, evalúa más especies. |
| `ESPECIES_PERMITIDAS` | Lista opcional de etiquetas permitidas; vacía = cualquier ave. |
| `INSTRUCCIONES` | Mensaje amigable cuando no se puede conectar con BirdNET. |

### Funciones principales

| Función | Qué hace |
|---|---|
| `comprobar_servicio()` | Hace una petición a la URL de BirdNET para saber si está activo. |
| `_semana_del_ano()` | Calcula la semana en formato esperado por BirdNET (1-48). |
| `_interpretar_etiqueta(etiqueta, confianza)` | Convierte `"Cientifico_Comun"` en un diccionario con nombres, tipo de sonido y confianza. |
| `analizar_audio(datos_wav, nombre)` | Envía el WAV al endpoint `/analyze`, recibe resultados, los interpreta y filtra no-aves/confianza. |

---

## 5.3 `core/views.py` — lógica web de la app principal

Aquí está la parte Django que atiende peticiones del usuario.

### Vistas de identificación (las clave)

| Vista | URL | Qué hace |
|---|---|---|
| `identificar(request)` | `/identificar/` | Renderiza la página del micrófono. Requiere login. |
| `analizar(request)` | `/analizar/` | Recibe audio por POST, valida, llama BirdNET, guarda detecciones válidas y responde JSON. |
| `historial(request)` | `/historial/` | Devuelve las últimas 50 detecciones del usuario en JSON. |
| `estado(request)` | `/estado/` | Confirma el motor PostgreSQL fijo y si BirdNET está activo. |

### Otras vistas importantes
- **Inicio/carrusel**: `inicio`, `carrusel_*`.
- **Autenticación/cuenta**: `entrar`, `registrarse`, `mi_cuenta`, `recuperar`, `recuperar_verificar`, `recuperar_nueva_clave`, `salir`.
- **PWA**: `service_worker` sirve `sw.js`.

### Cómo explicar `analizar()`
> “Recibe el archivo `audio`, hace validaciones básicas, lo manda a `analizar_audio()`, filtra por confianza mínima, crea objetos `Deteccion` en la base de datos y devuelve un JSON con los resultados guardados”.

---

## 5.4 `core/urls.py` — rutas de la app principal

Conecta URLs con vistas.

Ejemplos:
- `""` → `inicio`
- `"identificar/"` → `identificar`
- `"analizar/"` → `analizar`
- `"historial/"` → `historial`
- `"estado/"` → `estado`

Esto permite que el JS llame `/analizar/` y Django sepa qué función ejecutar.

---

## 5.5 `estaticos/js/identificar.js` — frontend del micrófono

Controla la experiencia de grabación en el navegador.

### Responsabilidades
- Pedir acceso al micrófono.
- Grabar audio con `AudioContext` / `ScriptProcessorNode`.
- Convertir muestras a WAV.
- Enviar el WAV a `/analizar/`.
- Mostrar estado: grabando, analizando, error, resultados.
- Cargar historial desde `/historial/`.
- Consultar estado de BirdNET en `/estado/`.

### Funciones clave (idea)

| Función | Qué hace |
|---|---|
| `pedirMicrofono()` | Solicita permisos de audio al navegador. |
| `grabar()` | Inicia captura de audio. |
| `detenerYAnalizar()` | Detiene grabación, arma WAV y lo envía. |
| `analizar(wav)` | Hace `POST /analizar/` con `FormData`. |
| `cargarHistorial()` | Pide `/historial/` y dibuja la lista. |
| `pintarResultados()` / `pintarError()` | Actualizan la interfaz. |

---

## 5.6 `core/management/commands/runserver.py` — arranque integrado

Extiende el `runserver` de Django.

### Qué agrega
- Puerto por defecto `0.0.0.0:3000`.
- Antes de iniciar Django, intenta arrancar BirdNET.
- Si `127.0.0.1:8080` ya está ocupado, asume que BirdNET ya está activo.
- Si no, ejecuta `servidor_birdnet.py` como subproceso.
- Al terminar, intenta cerrar el proceso BirdNET.

Esto simplifica la ejecución: un solo comando levanta web + analizador.

---

## 5.7 `core/models.py` — datos guardados

### Modelos relevantes
- **`Ave`**: aves del carrusel/portada.
- **`Deteccion`**: resultado de una identificación por audio. Guarda usuario, especie en inglés/español, nombre científico, tipo de sonido, confianza y fecha.
- **`CodigoRecuperacion`**: códigos para recuperar contraseña.
- **`ControlAcceso`**: controla intentos fallidos y bloqueo temporal.

`Deteccion` es importante porque convierte una predicción del modelo en un registro histórico.

---

## 5.8 Apps `aves` y `contenido`

### `aves/`
Se enfoca en la comunidad de observación:
- registrar avistamientos,
- comentar,
- validar,
- aprobar por administrador,
- ver mapa y estadísticas.

Archivos clave: `models.py`, `views.py`, `forms.py`, `urls.py`, `estadisticas.py`.

### `contenido/`
Maneja contenido del sitio:
- parques/lugares (`LugarObservacion`, `FotoParque`),
- noticias,
- preguntas frecuentes,
- mensajes de contacto,
- secciones activables/desactivables.

Archivos clave: `models.py`, `views.py`, `forms.py`, `urls.py`.

---

## 6. Glosario rápido

| Término | Definición simple |
|---|---|
| **BirdNET** | Modelo de IA que identifica aves por sonido. |
| **Confianza** | Porcentaje/probabilidad de que la predicción sea correcta. |
| **WAV** | Archivo de audio usado para enviar la grabación. |
| **Endpoint** | URL que recibe una petición y ejecuta una acción. |
| **Vista** | Función Python que responde a una URL. |
| **Modelo Django** | Clase que representa una tabla de la base de datos. |
| **ORM** | Forma de consultar la BD con Python en vez de SQL directo. |
| **POST** | Método HTTP usado para enviar datos/archivos. |
| **JSON** | Formato de texto para intercambiar datos entre frontend y backend. |
| **CSRF** | Protección de seguridad para formularios/peticiones POST. |
| **PostgreSQL** | Base de datos relacional que usa el proyecto; se configura con `DATABASE_URL`. |
| **Migración** | Cambio versionado en la estructura de la base de datos. |

---

## 7. Guion corto para explicarlo al instructor (2-4 minutos)

Puedes decir algo así:

> “Mi proyecto se llama BirdWatch. Es una aplicación web en Django para identificar aves por su canto en San Antonio del Tequendama. El usuario entra a la página de identificar, graba un audio desde el navegador y ese audio se convierte a WAV.  
>  
> El archivo `identificar.js` envía ese WAV al endpoint `/analizar/` de Django. La vista `analizar()` valida el archivo y llama a la función `analizar_audio()` en `core/birdnet.py`.  
>  
> `birdnet.py` no analiza el audio directamente, sino que actúa como cliente: arma una petición multipart con el audio y un JSON de configuración, y la envía al servidor local de BirdNET en el puerto 8080.  
>  
> Ese servidor está en `servidor_birdnet.py`. Allí se carga el modelo BirdNET V2.4, se analiza el audio por fragmentos y se devuelven las especies con su confianza.  
>  
> Después Django interpreta las etiquetas, descarta ruidos o clases que no son aves, filtra por un umbral mínimo de confianza y guarda las detecciones válidas en el modelo `Deteccion`. Finalmente, el frontend muestra los resultados y el historial.  
>  
> Además, el proyecto tiene módulos de comunidad: avistamientos, comentarios, validaciones, mapa, parques y contenido administrable. Para facilitar la ejecución, personalicé el comando `runserver` para que levante Django y BirdNET al mismo tiempo”.

---

## 8. Preguntas que te puede hacer el instructor (y respuestas)

### ¿Dónde entra el audio?
En el navegador, desde `estaticos/js/identificar.js`, usando el micrófono.

### ¿Qué formato de audio se envía?
WAV mono a 48 kHz.

### ¿Django analiza el audio?
No directamente. Django recibe el audio y lo reenvía al servicio BirdNET (`servidor_birdnet.py`).

### ¿Dónde se usa el modelo de IA?
En `servidor_birdnet.py`, mediante `birdnet_analyzer` y los archivos del modelo V2.4.

### ¿Cómo se evita que detecte voces humanas o ruido?
En `core/birdnet.py` hay `ETIQUETAS_NO_AVE` y un umbral `CONFIANZA_MINIMA = 0.20`.

### ¿Dónde se guardan los resultados?
En el modelo `Deteccion` (`core/models.py`), creado desde `core/views.py`.

### ¿Cómo sabe el frontend si BirdNET está activo?
Consulta `/estado/`, que llama `comprobar_servicio()`.

### ¿Por qué hay dos servidores?
Django maneja la web y la BD; BirdNET es un servicio separado especializado en analizar audio. Separarlos hace el código más claro y modular.

---

## 9. Sugerencia para explicar en vivo

1. Muestra la estructura de carpetas.
2. Abre `identificar.js` y explica “graba y envía”.
3. Abre `core/views.py` y explica `analizar()`.
4. Abre `core/birdnet.py` y explica `analizar_audio()`.
5. Abre `servidor_birdnet.py` y explica `analizar()`/`analizar_archivo()`.
6. Cierra con “se guarda en `Deteccion` y se muestra en pantalla”.

Ese orden sigue el mismo camino que recorre el audio. Es el más fácil de entender.
