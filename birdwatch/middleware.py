"""Middleware para responder con un mensaje amigable si se supera el límite de subida."""
from django.contrib import messages
from django.core.exceptions import RequestDataTooBig
from django.shortcuts import redirect


class LimiteSubidaMiddleware:
    """Captura RequestDataTooBig y redirige con un mensaje claro en lugar de mostrar error 500."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            return self.get_response(request)
        except RequestDataTooBig:
            messages.error(
                request,
                "Los datos o el archivo enviados superan el límite máximo permitido (5 MB).",
            )
            return redirect(request.get_full_path() or "/")
