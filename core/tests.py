"""Pruebas del control de acceso y de la longitud de las contraseñas."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .forms import CuentaForm, IngresoForm, NuevaClaveForm, RegistroForm
from .forms import CLAVE_MAXIMA, CLAVE_MINIMA
from .models import CodigoRecuperacion, ControlAcceso


class BloqueoAccesoTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="prueba",
            first_name="Prueba",
            email="prueba@birdwatch.local",
            password="ClaveSegura123!",
        )
        self.datos = {"correo": self.usuario.email}

    def _intentar(self, contrasena):
        return self.client.post("/entrar/", {**self.datos, "contrasena": contrasena})

    def _errores(self, respuesta):
        return " ".join(respuesta.context["form"].non_field_errors())

    def test_tres_fallos_bloquean_la_cuenta(self):
        self.assertIn("Te quedan 2 intentos", self._errores(self._intentar("mala1")))
        self.assertIn("Te queda 1 intento", self._errores(self._intentar("mala2")))
        respuesta = self._intentar("mala3")
        self.assertIn("bloqueada durante 15 minutos", self._errores(respuesta))

        control = ControlAcceso.objects.get(usuario=self.usuario)
        self.assertEqual(control.intentos_fallidos, 3)
        self.assertIsNotNone(control.bloqueado_hasta)
        self.assertTrue(control.esta_bloqueado())

        # Ni la contraseña correcta permite entrar mientras esté bloqueada.
        self.assertIn("bloqueada temporalmente", self._errores(self._intentar("ClaveSegura123!")))

    def test_el_bloqueo_vence_y_la_clave_correcta_entra(self):
        for intento in range(3):
            self._intentar(f"mala{intento}")
        control = ControlAcceso.objects.get(usuario=self.usuario)
        control.bloqueado_hasta = timezone.now() - timedelta(minutes=1)
        control.save(update_fields=["bloqueado_hasta"])

        respuesta = self._intentar("ClaveSegura123!")
        self.assertEqual(respuesta.status_code, 302)
        control.refresh_from_db()
        self.assertEqual(control.intentos_fallidos, 0)
        self.assertIsNone(control.bloqueado_hasta)

    def test_un_acierto_reinicia_los_intentos(self):
        self._intentar("mala1")
        self._intentar("mala2")
        respuesta = self._intentar("ClaveSegura123!")
        self.assertEqual(respuesta.status_code, 302)

        control = ControlAcceso.objects.get(usuario=self.usuario)
        self.assertEqual(control.intentos_fallidos, 0)
        self.assertIsNone(control.bloqueado_hasta)


class CuentaTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="maria-jose",
            first_name="María José",
            email="maria@example.com",
            password="ClaveSegura123!",
        )
        self.client.force_login(self.usuario)

    def test_registro_usa_nombre_como_username(self):
        self.client.logout()
        respuesta = self.client.post(
            "/registrarse/",
            {
                "nombre": "Juan Pérez",
                "correo": "juan@example.com",
                "contrasena1": "ClaveSegura123!",
                "contrasena2": "ClaveSegura123!",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        creado = get_user_model().objects.get(email="juan@example.com")
        self.assertEqual(creado.username, "juan-perez")
        self.assertEqual(creado.first_name, "Juan Pérez")

    def test_username_unico_para_nombres_repetidos(self):
        get_user_model().objects.create_user(
            username="juan-perez",
            first_name="Juan Pérez",
            email="otro@example.com",
            password="ClaveSegura123!",
        )
        self.client.logout()
        self.client.post(
            "/registrarse/",
            {
                "nombre": "Juan Pérez",
                "correo": "juan2@example.com",
                "contrasena1": "ClaveSegura123!",
                "contrasena2": "ClaveSegura123!",
            },
        )
        self.assertEqual(
            get_user_model().objects.get(email="juan2@example.com").username,
            "juan-perez-2",
        )

    def test_cambiar_correo_y_nombre_actualiza_username(self):
        respuesta = self.client.post(
            "/cuenta/",
            {
                "nombre": "Ana María",
                "correo": "nueva@example.com",
                "contrasena_actual": "ClaveSegura123!",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.email, "nueva@example.com")
        self.assertEqual(self.usuario.first_name, "Ana María")
        self.assertEqual(self.usuario.username, "ana-maria")

        self.client.logout()
        entrada = self.client.post(
            "/entrar/", {"correo": "nueva@example.com", "contrasena": "ClaveSegura123!"}
        )
        self.assertEqual(entrada.status_code, 302)

    def test_cambiar_correo_requiere_clave_actual_correcta(self):
        respuesta = self.client.post(
            "/cuenta/",
            {
                "nombre": "María José",
                "correo": "nueva@example.com",
                "contrasena_actual": "incorrecta",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("La contraseña actual no es correcta.", respuesta.content.decode())
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.email, "maria@example.com")


class LongitudClaveTests(TestCase):
    """Las contraseñas van de 8 a 128 caracteres en todos los formularios."""

    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="clave-tests",
            first_name="María José",
            email="clave@example.com",
            password="ClaveSegura123!",
        )

    def _registro(self, clave):
        return RegistroForm(
            {
                "nombre": "María José",
                "correo": "clave-nueva@example.com",
                "contrasena1": clave,
                "contrasena2": clave,
            }
        )

    def test_registro_rechaza_clave_de_5000_caracteres(self):
        forma = self._registro("a" * 5000)
        self.assertFalse(forma.is_valid())
        self.assertIn(
            "La contraseña no puede tener más de 128 caracteres.",
            forma.errors["contrasena1"],
        )

    def test_registro_acepta_clave_de_128_caracteres(self):
        clave = ("ClaveSegura123!" + "a" * CLAVE_MAXIMA)[:CLAVE_MAXIMA]
        self.assertTrue(self._registro(clave).is_valid())

    def test_registro_rechaza_clave_corta(self):
        forma = self._registro("a" * (CLAVE_MINIMA - 1))
        self.assertFalse(forma.is_valid())
        self.assertIn(
            "La contraseña debe tener al menos 8 caracteres.",
            forma.errors["contrasena1"],
        )

    def test_registro_por_http_no_crea_usuario_con_clave_larga(self):
        clave = "a" * 5000
        respuesta = self.client.post(
            "/registrarse/",
            {
                "nombre": "María José",
                "correo": "clave-larga@example.com",
                "contrasena1": clave,
                "contrasena2": clave,
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(
            respuesta, "La contraseña no puede tener más de 128 caracteres."
        )
        self.assertFalse(
            get_user_model().objects.filter(email="clave-larga@example.com").exists()
        )

    def test_ingreso_y_cuenta_rechazan_clave_larga(self):
        larga = "x" * (CLAVE_MAXIMA + 1)
        entrada = IngresoForm({"correo": self.usuario.email, "contrasena": larga})
        self.assertFalse(entrada.is_valid())
        self.assertIn(
            "La contraseña no puede tener más de 128 caracteres.",
            entrada.errors["contrasena"],
        )

        cuenta = CuentaForm(
            {
                "nombre": "María José",
                "correo": self.usuario.email,
                "contrasena_actual": larga,
            },
            usuario=self.usuario,
        )
        self.assertFalse(cuenta.is_valid())
        self.assertIn(
            "La contraseña no puede tener más de 128 caracteres.",
            cuenta.errors["contrasena_actual"],
        )

    def test_nueva_clave_rechaza_clave_larga(self):
        larga = "x" * (CLAVE_MAXIMA + 1)
        forma = NuevaClaveForm({"contrasena1": larga, "contrasena2": larga})
        forma.usuario = self.usuario
        self.assertFalse(forma.is_valid())
        self.assertIn(
            "La contraseña no puede tener más de 128 caracteres.",
            forma.errors["contrasena1"],
        )

    def test_plantillas_muestran_el_limite(self):
        limite = f'maxlength="{CLAVE_MAXIMA}"'
        for url in ("/registrarse/", "/entrar/"):
            self.assertContains(self.client.get(url), limite)

        self.client.force_login(self.usuario)
        self.assertContains(self.client.get("/cuenta/"), limite)

        codigo = CodigoRecuperacion.crear(self.usuario)
        sesion = self.client.session
        sesion["recuperar_usuario_id"] = self.usuario.pk
        sesion["recuperar_codigo_id"] = codigo.pk
        sesion.save()
        self.assertContains(self.client.get("/recuperar/nueva-clave/"), limite)
