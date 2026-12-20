"""Comandos netsh generados (no se ejecuta nada) y lectura de la configuración IP."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from netmanager import windows  # noqa: E402
from netmanager.perfiles import ErrorValidacion, Perfil  # noqa: E402

BASE = ["netsh", "interface", "ipv4"]


class Comandos(unittest.TestCase):
    def test_perfil_dhcp(self):
        cmds = windows.comandos_perfil(Perfil(nombre="A", adaptador="Wi-Fi 2"))
        self.assertEqual(cmds, [BASE + ["set", "address", "Wi-Fi 2", "dhcp"],
                                BASE + ["set", "dnsservers", "Wi-Fi 2", "dhcp"]])

    def test_perfil_fijo_con_dos_dns(self):
        p = Perfil(nombre="Casa", adaptador="Ethernet", dhcp=False, ip="192.168.1.50", mascara="/24",
                   puerta_enlace="192.168.1.1", dns_auto=False, dns=["1.1.1.1", "1.0.0.1"])
        self.assertEqual(windows.comandos_perfil(p), [
            BASE + ["set", "address", "Ethernet", "static", "192.168.1.50", "255.255.255.0", "192.168.1.1"],
            BASE + ["set", "dnsservers", "Ethernet", "static", "1.1.1.1", "primary", "validate=no"],
            BASE + ["add", "dnsservers", "Ethernet", "1.0.0.1", "index=2", "validate=no"],
        ])

    def test_sin_router(self):
        p = Perfil(nombre="Lab", adaptador="Ethernet", dhcp=False, ip="10.0.0.5", mascara="/8")
        self.assertEqual(windows.comandos_perfil(p)[0][-2:], ["10.0.0.5", "255.0.0.0"])

    def test_rechaza_datos_peligrosos(self):
        with self.assertRaises(ValueError):
            windows.comandos_dns('Eth" & calc', ["1.1.1.1"])
        with self.assertRaises(ValueError):
            windows.comandos_dns("", None)
        with self.assertRaises(ErrorValidacion):
            windows.comandos_dns("Ethernet", ["1.1.1.1 & calc"])
        with self.assertRaises(ErrorValidacion):
            windows.comandos_perfil(Perfil(nombre="X", adaptador="Ethernet", dhcp=False, ip="-1"))

    def test_texto_comando_entrecomilla(self):
        self.assertEqual(windows.texto_comando(BASE + ["set", "address", "Wi-Fi 2", "dhcp"]),
                         'netsh interface ipv4 set address "Wi-Fi 2" dhcp')

    def test_ejecutar_programa_inexistente(self):
        ok, msg = windows.ejecutar(["programa-que-no-existe-123"])
        self.assertFalse(ok)
        self.assertIn("No se encontró", msg)


class Configuracion(unittest.TestCase):
    def test_interpretar_json_de_powershell(self):
        texto = ('aviso previo\n{"dns":{"Ethernet":["1.1.1.1","8.8.8.8"],"Wi-Fi":"9.9.9.9","vEth":[]},'
                 '"gw":{"Ethernet":"192.168.1.1","Wi-Fi":"0.0.0.0"},"dhcp":{"Ethernet":"Enabled"}}')
        r = windows.interpretar_configuracion(texto)
        self.assertEqual(r["dns"], {"Ethernet": ["1.1.1.1", "8.8.8.8"], "Wi-Fi": ["9.9.9.9"], "vEth": []})
        self.assertEqual(r["gw"], {"Ethernet": "192.168.1.1", "Wi-Fi": ""})
        self.assertEqual(r["dhcp"], {"Ethernet": "Enabled"})

    def test_interpretar_basura(self):
        self.assertEqual(windows.interpretar_configuracion("no es json"), {})
        self.assertEqual(windows.interpretar_configuracion(""), {})
        self.assertEqual(windows.interpretar_configuracion("[1,2]"), {})

    @unittest.skipUnless(windows.ES_WINDOWS, "solo en Windows")
    def test_lectura_real_en_windows(self):
        r = windows.leer_configuracion_ip()
        self.assertIsInstance(r, dict)


if __name__ == "__main__":
    unittest.main()
