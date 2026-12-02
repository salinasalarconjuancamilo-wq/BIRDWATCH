"""Envía un correo de prueba para verificar la configuración SMTP.

Uso:

    python manage.py probar_correo destinatario@ejemplo.com

Si no hay SMTP configurado, Django usa el backend de consola y el mensaje solo
aparece en la terminal. En ese caso revisa las variables EMAIL_* en `.env`.
"""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Envía un correo de prueba con la configuración SMTP actual."

    def add_arguments(self, parser):
        parser.add_argument(
            "destinatario",
            help="Correo electrónico que recibirá la prueba.",
        )

    def handle(self, *args, **options):
        destino = options["destinatario"]

        self.stdout.write(f"Backend:   {settings.EMAIL_BACKEND}")
        self.stdout.write(
            f"Servidor:  {settings.EMAIL_HOST or '(ninguno)'}:{settings.EMAIL_PORT}"
        )
        self.stdout.write(f"Remitente: {settings.DEFAULT_FROM_EMAIL}")

        if settings.EMAIL_BACKEND.endswith("console.EmailBackend"):
            self.stdout.write(
                self.style.WARNING(
                    "No hay SMTP configurado: el correo solo se imprimirá en esta "
                    "terminal. Define EMAIL_HOST, EMAIL_HOST_USER y "
                    "EMAIL_HOST_PASSWORD en el archivo .env."
                )
            )

        try:
            send_mail(
                "Prueba de correo de BirdWatch",
                (
                    "Este es un correo de prueba de BirdWatch.\n\n"
                    "Si lo recibes, el envío de correos está configurado "
                    "correctamente y la recuperación de contraseña funcionará.\n\n"
                    "Equipo BirdWatch"
                ),
                settings.DEFAULT_FROM_EMAIL,
                [destino],
                fail_silently=False,
            )
        except Exception as error:
            raise CommandError(f"No se pudo enviar el correo: {error}") from error

        self.stdout.write(self.style.SUCCESS(f"Correo de prueba enviado a {destino}."))
