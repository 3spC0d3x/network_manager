"""Línea de comandos y, si hay pantalla, que la ventana se abre con cada estilo."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from netmanager import __version__  # noqa: E402
from netmanager.app import main  # noqa: E402


class Cli(unittest.TestCase):
    def test_version(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida), self.assertRaises(SystemExit):
            main(["--version"])
        self.assertIn(__version__, salida.getvalue())

    def test_listar_json(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.assertEqual(main(["--listar", "--json", "--todos"]), 0)
        datos = json.loads(salida.getvalue())
        self.assertTrue(datos)
        self.assertIn("ipv4", datos[0])


def _hay_pantalla() -> bool:
    try:
        import tkinter
        tkinter.Tk().destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(_hay_pantalla(), "sin pantalla o sin tkinter")
class Ventana(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["NETMANAGER_DATOS"] = self.tmp.name

    def tearDown(self):
        os.environ.pop("NETMANAGER_DATOS", None)
        self.tmp.cleanup()

    def _esperar(self, app, condicion, segundos=5.0):
        import time
        limite = time.monotonic() + segundos
        while not condicion() and time.monotonic() < limite:
            app.root.update()
            time.sleep(0.02)
        return condicion()

    def test_cambiar_estilo_con_carga_pendiente_no_para_la_cola(self):
        import threading

        from netmanager.gui.ventana import App
        app = App()
        errores = []
        app.root.report_callback_exception = lambda *a: errores.append(a)
        try:
            soltar = threading.Event()
            caja_vieja = app.secciones["diagnostico"].caja
            # Resultado pendiente que escribe en un widget que va a desaparecer.
            app.en_segundo_plano(lambda: soltar.wait(5),
                                 lambda _r: caja_vieja.insert("end", "tarde"))
            otro = next(e for e in app.estilos.values() if e.id != app.estilo.id)
            app.cambiar_estilo(otro.nombre)
            soltar.set()
            llegado = []
            app.en_segundo_plano(lambda: 42, llegado.append)
            self.assertTrue(self._esperar(app, lambda: llegado == [42]), "la cola se paró")
            self.assertEqual(errores, [])
        finally:
            app.root.destroy()

    def test_abre_cada_estilo_y_seccion(self):
        from netmanager.gui.ventana import SECCIONES, App
        app = App()
        errores = []
        app.root.report_callback_exception = lambda *a: errores.append(a)
        try:
            for estilo in list(app.estilos.values()):
                app.cambiar_estilo(estilo.nombre)
                self.assertEqual(app.estilo.id, estilo.id)
                for clave, _t, _c in SECCIONES:
                    app.mostrar(clave)
                    app.root.update()
            self.assertEqual(errores, [])
        finally:
            app.root.destroy()


if __name__ == "__main__":
    unittest.main()
