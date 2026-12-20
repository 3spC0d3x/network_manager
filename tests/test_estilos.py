"""Carga de estilos según el contrato de la carpeta común `_estilos`."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from netmanager import estilos  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


def tokens(**cambios):
    t = dict(estilos.EMERGENCIA.tokens)
    t.update(cambios)
    return {k: v for k, v in t.items() if v is not None}


class Validacion(unittest.TestCase):
    def test_estilo_correcto(self):
        e = estilos.estilo_desde_dict({"id": "x", "nombre": "X", "tokens": tokens()})
        self.assertEqual((e.id, e.nombre, e["fondo"]), ("x", "X", "#030509"))
        self.assertTrue(e.scanlines)

    def test_rechazos(self):
        malos = [
            {"id": "x", "tokens": tokens(desconocida="#000000")},
            {"id": "x", "tokens": tokens(fondo="negro")},
            {"id": "x", "tokens": tokens(fondo=None)},  # falta obligatoria
            {"id": "X Mayus", "tokens": tokens()},
            {"id": "x", "tokens": "no"},
            {"id": "x", "tokens": tokens(texto=123)},
            "no es un objeto",
        ]
        for d in malos:
            self.assertIsNone(estilos.estilo_desde_dict(d), d)

    def test_opcionales(self):
        e = estilos.estilo_desde_dict({"id": "x", "tokens": tokens(**{"sobre-acento": None, "scanlines": None,
                                                                       "radio": None})})
        self.assertEqual(e.sobre_acento, e["fondo"])
        self.assertFalse(e.scanlines)
        self.assertEqual(e.nombre, "x")


class Carpetas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_lista_json_y_sueltos(self):
        (self.dir / "estilos").mkdir()
        lista = {"porDefecto": "b", "estilos": [{"id": "a", "tokens": tokens()},
                                                {"id": "roto", "tokens": {"fondo": "#000000"}}]}
        (self.dir / "lista.json").write_text(json.dumps(lista), encoding="utf-8")
        (self.dir / "estilos" / "b.json").write_text(json.dumps({"id": "b", "tokens": tokens()}), encoding="utf-8")
        (self.dir / "estilos" / "c.json").write_text("{roto", encoding="utf-8")
        encontrados, defecto, carpeta = estilos.cargar_estilos([self.dir / "no-existe", self.dir])
        self.assertEqual(sorted(encontrados), ["a", "b"])
        self.assertEqual((defecto, carpeta), ("b", self.dir))

    def test_por_defecto_inexistente_vuelve_a_ghost(self):
        lista = {"porDefecto": "zzz", "estilos": [{"id": "ghost", "tokens": tokens()},
                                                  {"id": "otro", "tokens": tokens()}]}
        (self.dir / "lista.json").write_text(json.dumps(lista), encoding="utf-8")
        _e, defecto, _c = estilos.cargar_estilos([self.dir])
        self.assertEqual(defecto, "ghost")

    def test_sin_nada_usa_emergencia(self):
        e, defecto, carpeta = estilos.cargar_estilos([self.dir])
        self.assertEqual((list(e), defecto, carpeta), (["ghost"], "ghost", None))

    def test_elegir_guardado_o_defecto(self):
        e, defecto, _ = estilos.cargar_estilos([RAIZ / "estilos"])
        self.assertEqual(estilos.elegir(e, "mono", defecto).id, "mono")
        self.assertEqual(estilos.elegir(e, "borrado", defecto).id, "ghost")
        self.assertEqual(estilos.elegir(e, None, defecto).id, "ghost")

    def test_copia_incluida_es_valida(self):
        e, _d = estilos.cargar_carpeta(RAIZ / "estilos")
        self.assertIn("ghost", e)
        self.assertIn("mono", e)


class Fuentes(unittest.TestCase):
    def test_familias_css(self):
        self.assertEqual(estilos.familias_css('"JetBrains Mono", \'Cascadia Mono\', Consolas, monospace'),
                         ["JetBrains Mono", "Cascadia Mono", "Consolas", "monospace"])

    def test_elegir_fuente(self):
        css = '"JetBrains Mono", "Cascadia Mono", Consolas, monospace'
        self.assertEqual(estilos.elegir_fuente(css, ["Arial", "consolas"]), "consolas")
        self.assertEqual(estilos.elegir_fuente(css, ["Arial"]), "TkFixedFont")
        self.assertEqual(estilos.elegir_fuente('"Inter", sans-serif', ["Segoe UI"]), "Segoe UI")
        self.assertEqual(estilos.elegir_fuente("Nada", []), "TkDefaultFont")


if __name__ == "__main__":
    unittest.main()
