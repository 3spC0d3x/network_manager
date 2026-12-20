"""Validación de perfiles y guardado en disco."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from netmanager.perfiles import AlmacenPerfiles, ErrorValidacion, Perfil, validar_mascara  # noqa: E402


def fija(**kw):
    datos = {"nombre": "Casa", "adaptador": "Ethernet", "dhcp": False, "ip": "192.168.1.50",
             "mascara": "/24", "puerta_enlace": "192.168.1.1"}
    datos.update(kw)
    return Perfil(**datos)


class Validacion(unittest.TestCase):
    def test_mascara_en_dos_formatos(self):
        self.assertEqual(validar_mascara("/24"), "255.255.255.0")
        self.assertEqual(validar_mascara("16"), "255.255.0.0")
        self.assertEqual(validar_mascara("255.255.255.128"), "255.255.255.128")
        for mala in ("255.0.255.0", "/33", "/0", "abc", ""):
            with self.assertRaises(ErrorValidacion, msg=mala):
                validar_mascara(mala)

    def test_ip_fija_correcta_se_normaliza(self):
        p = fija(ip=" 192.168.1.50 ").validado()
        self.assertEqual((p.ip, p.mascara, p.puerta_enlace), ("192.168.1.50", "255.255.255.0", "192.168.1.1"))

    def test_errores_claros(self):
        casos = [
            fija(nombre="  "),
            fija(ip="300.1.1.1"),
            fija(ip="192.168.1.0"),        # dirección de red
            fija(ip="192.168.1.255"),      # difusión
            fija(puerta_enlace="10.0.0.1"),  # fuera de la red
            fija(puerta_enlace="192.168.1.50"),  # igual que la IP
            fija(dns_auto=False, dns=["", ""]),
            fija(dns_auto=False, dns=["1.1.1.1", "8.8.8.8", "9.9.9.9"]),
            fija(dns_auto=False, dns=["1.1.1.1; calc"]),
        ]
        for p in casos:
            with self.assertRaises(ErrorValidacion, msg=repr(p)):
                p.validado()

    def test_dhcp_ignora_campos_de_ip(self):
        p = Perfil(nombre="Auto", adaptador="Wi-Fi", dhcp=True, ip="basura").validado()
        self.assertEqual(p.ip, "")

    def test_sin_router_vale(self):
        self.assertEqual(fija(puerta_enlace="").validado().puerta_enlace, "")


class Almacen(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.ruta = Path(self.dir.name) / "sub" / "perfiles.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_guardar_cargar_editar_borrar(self):
        a = AlmacenPerfiles(self.ruta)
        a.poner(fija())
        a.poner(Perfil(nombre="Portátil", adaptador="Wi-Fi", dns_auto=False, dns=["1.1.1.1"]))
        b = AlmacenPerfiles(self.ruta)
        self.assertEqual([p.nombre for p in b.cargar()], ["Casa", "Portátil"])
        b.poner(fija(nombre="Casa 2", ip="192.168.1.60"), nombre_anterior="Casa")
        self.assertEqual(b.buscar("casa 2").ip, "192.168.1.60")
        self.assertIsNone(b.buscar("Casa"))
        with self.assertRaises(ErrorValidacion):
            b.poner(fija(nombre="Portátil"), nombre_anterior="Casa 2")
        self.assertTrue(b.borrar("PORTÁTIL"))
        self.assertFalse(b.borrar("no existe"))
        self.assertEqual(len(AlmacenPerfiles(self.ruta).cargar()), 1)
        self.assertEqual(list(self.ruta.parent.glob(".perfiles-*")), [])  # sin temporales

    def test_archivo_danado_no_se_pierde(self):
        self.ruta.parent.mkdir(parents=True)
        self.ruta.write_text("{esto no es json", encoding="utf-8")
        a = AlmacenPerfiles(self.ruta)
        self.assertEqual(a.cargar(), [])
        self.assertIn("No se pudo leer", a.error_carga)
        self.assertEqual(self.ruta.with_name("perfiles.json.danado").read_text(encoding="utf-8"),
                         "{esto no es json")


if __name__ == "__main__":
    unittest.main()
