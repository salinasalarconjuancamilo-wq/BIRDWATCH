"""Pruebas del registro y filtrado de avistamientos."""
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Avistamiento, Ave


class ZonaLibreTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="observador",
            first_name="Observador",
            email="observador@example.com",
            password="ClaveSegura123!",
        )
        self.ave = Ave.objects.create(nombre_comun="Mirla lugubris")
        self.client.force_login(self.usuario)

    def test_formulario_acepta_zona_escrita_por_el_usuario(self):
        respuesta = self.client.post(
            "/avistamientos/nuevo/",
            {
                "ave": self.ave.pk,
                "fecha": date.today().isoformat(),
                "lugar": "Sendero principal",
                "zona": "Zona que inventé junto al arroyo",
                "latitud": "",
                "longitud": "",
                "cantidad": "2",
                "notas": "",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            Avistamiento.objects.get().zona, "Zona que inventé junto al arroyo"
        )

    def test_filtro_de_zonas_incluye_las_escritas_por_usuarios(self):
        Avistamiento.objects.create(
            ave=self.ave,
            fecha=date.today(),
            lugar="Sendero",
            zona="Mi rincón favorito",
            aprobado=True,
        )
        listado = self.client.get("/avistamientos/")
        self.assertContains(listado, 'value="Mi rincón favorito"')

        filtrados = self.client.get("/avistamientos/", {"zona": "Mi rincón favorito"})
        self.assertEqual(len(list(filtrados.context["avistamientos"])), 1)
        self.assertContains(filtrados, "Mi rincón favorito")

    def test_detalle_muestra_la_zona_escrita(self):
        avistamiento = Avistamiento.objects.create(
            ave=self.ave,
            usuario=self.usuario,
            fecha=date.today(),
            lugar="Sendero",
            zona="Ladera norte, cerca del puente",
            aprobado=True,
        )
        respuesta = self.client.get(f"/avistamientos/{avistamiento.pk}/")
        self.assertContains(respuesta, "Ladera norte, cerca del puente")
