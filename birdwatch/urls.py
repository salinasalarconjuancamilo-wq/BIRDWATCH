"""URLs principales del proyecto BIRDWATCH."""
import os
import re

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from aves import views as aves_views

# Errores HTTP con plantillas propias (sin trazas ni rutas internas).
handler400 = "birdwatch.errores.error400"
handler403 = "birdwatch.errores.error403"
handler404 = "birdwatch.errores.error404"
handler500 = "birdwatch.errores.error500"

urlpatterns = [
    path("admin/", admin.site.urls),
    # Portada alterna de la app aves (se conserva por compatibilidad).
    path("portada/", aves_views.home, name="home"),
    # Comunidad: avistamientos, comentarios, validaciones y aprobación.
    path("avistamientos/", include("aves.urls")),
    # Mapa interactivo y estadísticas (rutas cortas de acceso público).
    path("mapa/", aves_views.mapa, name="mapa"),
    path("mapa/datos/", aves_views.lugares_json, name="lugares_json"),
    path("estadisticas/", aves_views.estadisticas, name="estadisticas"),
    # Contenido dinámico: noticias, ayuda, contacto y código de conducta.
    path("", include("contenido.urls")),
    # App principal (inicio, login, identificador BirdNET, historial...).
    path("", include("core.urls")),
]

# Servir las fotos subidas en desarrollo: con DEBUG=True o al usar el
# ``runserver`` del proyecto (que marca BIRDWATCH_SERVIR_MEDIOS). En
# producción los medios los sirve el servidor web, no Django.
if settings.DEBUG or os.environ.get("BIRDWATCH_SERVIR_MEDIOS") == "1":
    urlpatterns += [
        re_path(
            r"^%s(?P<path>.*)$" % re.escape(settings.MEDIA_URL.lstrip("/")),
            serve,
            {"document_root": settings.MEDIA_ROOT},
        )
    ]
