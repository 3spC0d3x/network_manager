"""Ping (interpretación en varios idiomas), validación de destinos y consulta DNS."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from netmanager import diagnostico as d  # noqa: E402

PING_ES = """
Haciendo ping a 1.1.1.1 con 32 bytes de datos:
Respuesta desde 1.1.1.1: bytes=32 tiempo=12ms TTL=57
Respuesta desde 1.1.1.1: bytes=32 tiempo=14ms TTL=57
Tiempo de espera agotado para esta solicitud.
Respuesta desde 1.1.1.1: bytes=32 tiempo<1m TTL=57
"""
PING_EN_LINUX = """
64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=10.4 ms
64 bytes from 1.1.1.1: icmp_seq=2 ttl=57 time=11.6 ms
"""


class Ping(unittest.TestCase):
    def test_windows_en_espanol(self):
        r = d.interpretar_ping(PING_ES, 4)
        self.assertEqual(r.tiempos_ms, [12.0, 14.0, 0.5])
        self.assertEqual(r.perdida, 25.0)
        self.assertIn("3/4 respuestas", r.resumen())

    def test_linux_en_ingles(self):
        r = d.interpretar_ping(PING_EN_LINUX, 2)
        self.assertAlmostEqual(r.media_ms, 11.0)
        self.assertAlmostEqual(r.jitter_ms, 1.2)
        self.assertEqual(r.perdida, 0.0)

    def test_sin_respuesta(self):
        r = d.interpretar_ping("Host de destino inaccesible.\n", 4)
        self.assertEqual((r.recibidos, r.perdida, r.media_ms), (0, 100.0, None))
        self.assertIn("Sin respuesta", r.resumen())

    def test_comando(self):
        cmd = d.comando_ping("example.com", 3)
        self.assertEqual(cmd[0], "ping")
        self.assertEqual(cmd[2], "3")
        self.assertEqual(cmd[-1], "example.com")
        self.assertEqual(d.comando_ping("1.1.1.1", 99)[2], "20")  # límite


class Destinos(unittest.TestCase):
    def test_validos(self):
        for host in ("1.1.1.1", "google.com", "router.local", "::1", "mi-pc"):
            self.assertTrue(d.validar_host(host))

    def test_invalidos(self):
        for host in ("", "-n 1000 x", "a b", "x;calc", "--help", "a" * 300, "-t"):
            with self.assertRaises(ValueError, msg=host):
                d.validar_host(host)

    def test_puerto_fuera_de_rango(self):
        with self.assertRaises(ValueError):
            d.probar_puerto("127.0.0.1", 70000)

    def test_puerto_local_cerrado(self):
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
        s.close()  # nadie escucha ahí
        abierto, _ms, _msg = d.probar_puerto("127.0.0.1", puerto, 1)
        self.assertFalse(abierto)

    def test_puerto_local_abierto(self):
        import socket
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
            abierto, _ms, msg = d.probar_puerto("127.0.0.1", s.getsockname()[1], 2)
        self.assertTrue(abierto, msg)


class ConsultaDns(unittest.TestCase):
    def test_paquete(self):
        p = d._paquete_dns("example.com", b"\x12\x34")
        self.assertEqual(p[:2], b"\x12\x34")
        self.assertIn(b"\x07example\x03com\x00", p)
        self.assertTrue(p.endswith(b"\x00\x01\x00\x01"))

    def test_servidor_local_falso(self):
        import socket
        import threading
        srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        srv.bind(("127.0.0.1", 0))
        srv.settimeout(5)

        def responder():
            datos, origen = srv.recvfrom(512)
            srv.sendto(datos[:2] + b"\x81\x80" + datos[4:], origen)

        hilo = threading.Thread(target=responder)
        hilo.start()
        try:
            ms = d.medir_servidor_dns("127.0.0.1", intentos=1, espera=3, puerto=srv.getsockname()[1])
        finally:
            hilo.join()
            srv.close()
        self.assertIsNotNone(ms)


if __name__ == "__main__":
    unittest.main()
