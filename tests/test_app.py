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
    def test_abre_cada_estilo_y_seccion(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["NETMANAGER_DATOS"] = tmp
            try:
                from netmanager.gui.ventana import SECCIONES, App
                app = App()
                for estilo in list(app.estilos.values()):
                    app.cambiar_estilo(estilo.nombre)
                    self.assertEqual(app.estilo.id, estilo.id)
                    for clave, _t, _c in SECCIONES:
                        app.mostrar(clave)
                        app.root.update()
                app.root.destroy()
            finally:
                os.environ.pop("NETMANAGER_DATOS", None)


if __name__ == "__main__":
    unittest.main()
