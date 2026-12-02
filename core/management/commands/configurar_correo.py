"""Configura el correo SMTP de forma guiada y envÃ­a una prueba real.

Uso:

    python manage.py configurar_correo

Pregunta el proveedor (Gmail, Outlook u otro), el correo y la contraseÃ±a de
aplicaciÃ³n; escribe el archivo ``.env`` y comprueba el envÃ­o con un mensaje
real. Si la prueba falla, no guarda nada y muestra el error exacto.

TambiÃ©n se puede usar sin preguntas:

    python manage.py configurar_correo --proveedor gmail \
        --correo tucorreo@gmail.com --clave "abcdabcdabcdabcd"
"""
from __future__ import annotations

import getpass
import re
import smtplib
from pathlib import Path

from django.conf import settings
from django.core.mail import get_connection, send_mail
from django.core.management.base import BaseCommand, CommandError

PROVEEDORES = {
    "1": {
        "id": "gmail",
        "nombre": "Gmail",
        "host": "smtp.gmail.com",
        "puerto": 587,
        "tls": True,
    },
    "2": {
        "id": "outlook",
        "nombre": "Outlook / Hotmail",
        "host": "smtp-mail.outlook.com",
        "puerto": 587,
        "tls": True,
    },
}


def guardar_env(ruta: Path, valores: dict[str, str]) -> None:
    """Escribe las variables EMAIL_* en ``.env`` conservando el resto."""
    lineas: list[str] = []
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            # Elimina tanto las lÃ­neas activas como los ejemplos comentados.
            if re.match(r"^\s*#?\s*EMAIL_[A-Z0-9_]+\s*=", linea):
                continue
            lineas.append(linea)
    while lineas and not lineas[-1].strip():
        lineas.pop()
    lineas.append("")
    lineas.append("# --- Correo saliente (configurado con configurar_correo) ---")
    for clave, valor in valores.items():
        lineas.append(f"{clave}={valor}")
    lineas.append("")
    ruta.write_text("\n".join(lineas), encoding="utf-8")


class Command(BaseCommand):
    help = "Configura el correo SMTP paso a paso y envÃ­a un correo de prueba."

    def add_arguments(self, parser):
        parser.add_argument(
            "--proveedor",
            choices=["gmail", "outlook", "otro"],
            help="Proveedor de correo (si se omite, se pregunta).",
        )
        parser.add_argument("--correo", help="Cuenta desde la que se envÃ­a.")
        parser.add_argument("--clave", help="ContraseÃ±a de aplicaciÃ³n.")
        parser.add_argument("--destino", help="Correo que recibe la prueba.")
        parser.add_argument("--host", help="Servidor SMTP (solo con --proveedor otro).")
        parser.add_argument("--puerto", type=int, help="Puerto SMTP (solo con --proveedor otro).")
        parser.add_argument("--ssl", action="store_true", help="Usar SSL (puerto 465).")
        parser.add_argument("--sin-prueba", action="store_true", help="Guardar sin enviar prueba.")

    # ---------------------------------------------------------------- ayudas
    def _preguntar(self, texto: str, defecto: str = "") -> str:
        try:
            valor = input(texto).strip()
        except EOFError as error:
            raise CommandError(
                "No hay entrada interactiva. Usa las opciones --proveedor, --correo y --clave."
            ) from error
        return valor or defecto

    def _elegir_proveedor(self) -> dict:
        self.stdout.write("Â¿Desde quÃ© proveedor vas a enviar?")
        self.stdout.write("  1) Gmail")
        self.stdout.write("  2) Outlook / Hotmail")
        self.stdout.write("  3) Otro")
        eleccion = self._preguntar("OpciÃ³n [1]: ", "1")
        if eleccion in PROVEEDORES:
            return dict(PROVEEDORES[eleccion])
        if eleccion == "3":
            host = self._preguntar("Servidor SMTP (ej. smtp.tuproveedor.com): ")
            puerto = int(self._preguntar("Puerto [587]: ", "587"))
            return {
                "id": "otro",
                "nombre": "Personalizado",
                "host": host,
                "puerto": puerto,
                "tls": puerto != 465,
            }
        raise CommandError("OpciÃ³n no vÃ¡lida. Elige 1, 2 o 3.")

    def _enviar_prueba(self, datos: dict) -> None:
        """Intenta enviar; si falla, prueba la seguridad alternativa (587/465)."""
        intentos = [
            (datos["puerto"], datos["tls"], not datos["tls"] and datos["puerto"] == 465),
        ]
        alterno = 465 if datos["puerto"] == 587 else 587
        intentos.append((alterno, alterno == 587, alterno == 465))

        errores = []
        for puerto, tls, ssl in intentos:
            try:
                conexion = get_connection(
                    backend="django.core.mail.backends.smtp.EmailBackend",
                    host=datos["host"],
                    port=puerto,
                    username=datos["correo"],
                    password=datos["clave"],
                    use_tls=tls,
                    use_ssl=ssl,
                    timeout=20,
                    fail_silently=False,
                )
                send_mail(
                    "Prueba de correo de BirdWatch",
                    (
                        "Este es un correo de prueba de BirdWatch.\n\n"
                        "Si lo recibes, la recuperaciÃ³n de contraseÃ±a ya envÃ­a el "
                        "cÃ³digo a tu bandeja.\n\nEquipo BirdWatch"
                    ),
                    f"BirdWatch <{datos['correo']}>",
                    [datos["destino"]],
                    connection=conexion,
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Correo enviado a {datos['destino']} usando el puerto {puerto}."
                    )
                )
                return
            except smtplib.SMTPAuthenticationError as error:
                raise CommandError(
                    "El servidor rechazÃ³ el usuario o la contraseÃ±a.\n"
                    "- Gmail: usa una ContraseÃ±a de aplicaciÃ³n de 16 letras "
                    "(no la clave normal). ActÃ­vala en "
                    "https://myaccount.google.com/apppasswords\n"
                    f"Detalle: {error}"
                ) from error
            except Exception as error:  # noqa: BLE001 - se reporta al usuario
                errores.append(f"puerto {puerto}: {error}")

        raise CommandError(
            "No se pudo enviar el correo. Revisa la conexiÃ³n, el antivirus/firewall "
            "y los datos del proveedor.\n" + "\n".join(errores)
        )

    # ------------------------------------------------------------------ main
    def handle(self, *args, **options):
        datos = None
        if options.get("proveedor"):
            clave = options["proveedor"]
            if clave == "otro":
                if not options.get("host"):
                    raise CommandError("Con --proveedor otro indica tambiÃ©n --host.")
                datos = {
                    "id": "otro",
                    "nombre": "Personalizado",
                    "host": options["host"],
                    "puerto": options.get("puerto") or 587,
                    "tls": not options.get("ssl"),
                }
            else:
                datos = dict(next(p for p in PROVEEDORES.values() if p["id"] == clave))
        else:
            datos = self._elegir_proveedor()

        correo = options.get("correo") or self._preguntar("Tu correo electrÃ³nico: ")
        if not correo or "@" not in correo:
            raise CommandError("Correo no vÃ¡lido.")

        clave = options.get("clave")
        if not clave:
            if datos["id"] == "gmail":
                self.stdout.write(
                    "Gmail no acepta tu contraseÃ±a normal: necesitas una "
                    "Â«ContraseÃ±a de aplicaciÃ³nÂ» de 16 letras."
                )
                self.stdout.write(
                    "CrÃ©ala en https://myaccount.google.com/apppasswords "
                    "(requiere verificaciÃ³n en dos pasos)."
                )
            try:
                clave = getpass.getpass("ContraseÃ±a de aplicaciÃ³n (no se muestra): ")
            except EOFError as error:
                raise CommandError("Falta la contraseÃ±a. Usa --clave.") from error
        clave = re.sub(r"\s+", "", clave)
        if not clave:
            raise CommandError("La contraseÃ±a quedÃ³ vacÃ­a. IntÃ©ntalo de nuevo.")

        datos["correo"] = correo
        datos["clave"] = clave
        datos["destino"] = options.get("destino") or self._preguntar(
            f"Correo que recibirÃ¡ la prueba [{correo}]: ", correo
        )

        if options.get("sin_prueba"):
            self.stdout.write("Se guardarÃ¡ la configuraciÃ³n sin enviar prueba.")
        else:
            self.stdout.write("Probando el envÃ­o real, espera unos segundos...")
            self._enviar_prueba(datos)

        valores = {
            "EMAIL_HOST": datos["host"],
            "EMAIL_PORT": str(datos["puerto"]),
            "EMAIL_USE_TLS": "1" if datos["tls"] else "0",
            "EMAIL_USE_SSL": "1" if not datos["tls"] and datos["puerto"] == 465 else "0",
            "EMAIL_HOST_USER": correo,
            "EMAIL_HOST_PASSWORD": clave,
            "EMAIL_FROM": f"BirdWatch <{correo}>",
        }
        ruta = Path(settings.BASE_DIR) / ".env"
        guardar_env(ruta, valores)

        self.stdout.write(self.style.SUCCESS(f"ConfiguraciÃ³n guardada en {ruta}."))
        self.stdout.write(
            "Reinicia el servidor (Ctrl+C y Â«python manage.py runserverÂ») para "
            "que la web use el correo real."
        )

