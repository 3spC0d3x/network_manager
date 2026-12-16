"""Pruebas de la lógica de NetworkManager (sin abrir la ventana).

Ejecutar:  python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from network_manager import NetworkManager  # noqa: E402


class PruebasNetworkManager(unittest.TestCase):
    def setUp(self):
        self.m = NetworkManager()

    def test_redes_por_defecto(self):
        self.assertEqual(self.m.networks, {"Home": "192.168.1.1", "Work": "10.0.0.1"})
        self.assertIsNone(self.m.current_network)

    def test_cambiar_a_red_conocida(self):
        self.m.change_network("Work")
        self.assertEqual(self.m.current_network, "10.0.0.1")

    def test_red_desconocida_no_cambia_nada(self):
        self.m.change_network("Casa de nadie")
        self.assertIsNone(self.m.current_network)

    def test_anadir_y_usar_red(self):
        self.m.add_network("Lab", "172.16.0.1")
        self.m.change_network("Lab")
        self.assertEqual(self.m.current_network, "172.16.0.1")

    def test_cambiar_dns(self):
        self.assertEqual(self.m.current_dns, "8.8.8.8")
        self.m.change_dns("1.1.1.1")
        self.assertEqual(self.m.current_dns, "1.1.1.1")

    def test_uso_de_red_real(self):
        texto = self.m.get_network_usage()
        self.assertRegex(texto, r"^Bytes sent: \d+, Bytes received: \d+$")


if __name__ == "__main__":
    unittest.main()
