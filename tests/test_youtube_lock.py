"""Tests de la lógica pura de youtube_lock (sin GTK ni pantalla).

El módulo importa gi al cargarse; en CI no hay GTK, así que se instala un
stub mínimo de gi/gi.repository antes de importarlo. Solo se prueban
funciones que no tocan la interfaz: hash de contraseña, config y URLs.
"""

import os
import stat
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock


class _ModuloStub(types.ModuleType):
    """Módulo falso: cualquier atributo es una clase vacía (Gtk.Window…)."""

    def __getattr__(self, nombre):
        clase = type(nombre, (), {})
        setattr(self, nombre, clase)
        return clase


def _instalar_stub_gi():
    if "gi" in sys.modules:
        return
    gi = types.ModuleType("gi")
    gi.require_version = lambda *args: None
    repository = types.ModuleType("gi.repository")
    for nombre in ("Gdk", "GLib", "Gtk", "WebKit2"):
        modulo = _ModuloStub("gi.repository." + nombre)
        setattr(repository, nombre, modulo)
        sys.modules["gi.repository." + nombre] = modulo
    gi.repository = repository
    sys.modules["gi"] = gi
    sys.modules["gi.repository"] = repository


_instalar_stub_gi()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import youtube_lock as yl  # noqa: E402


class TestHashPassword(unittest.TestCase):
    def test_salt_aleatorio_por_llamada(self):
        uno = yl.hash_password("secreto")
        otro = yl.hash_password("secreto")
        self.assertNotEqual(uno["salt"], otro["salt"])
        self.assertNotEqual(uno["hash"], otro["hash"])
        self.assertEqual(len(bytes.fromhex(uno["salt"])), 16)
        self.assertEqual(len(bytes.fromhex(uno["hash"])), 32)

    def test_check_password_correcta_e_incorrecta(self):
        cfg = yl.hash_password("secreto")
        self.assertTrue(yl.check_password(cfg, "secreto"))
        self.assertFalse(yl.check_password(cfg, "otra"))
        self.assertFalse(yl.check_password(cfg, ""))

    def test_check_password_config_invalida(self):
        self.assertFalse(yl.check_password({}, "secreto"))
        self.assertFalse(yl.check_password({"salt": "zz", "hash": "00"}, "secreto"))
        self.assertFalse(yl.check_password({"salt": None, "hash": None}, "secreto"))


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config_dir = Path(self.tmp.name) / "youtube-lock"
        parche = mock.patch.multiple(
            yl,
            CONFIG_DIR=config_dir,
            CONFIG_FILE=config_dir / "config.json",
        )
        parche.start()
        self.addCleanup(parche.stop)

    def test_guardar_y_cargar(self):
        cfg = yl.hash_password("secreto")
        yl.save_config(cfg)
        cargada = yl.load_config()
        self.assertEqual(cargada, cfg)
        self.assertTrue(yl.check_password(cargada, "secreto"))

    @unittest.skipUnless(os.name == "posix", "permisos POSIX")
    def test_config_solo_legible_por_el_dueno(self):
        yl.save_config(yl.hash_password("secreto"))
        modo = stat.S_IMODE(os.stat(yl.CONFIG_FILE).st_mode)
        self.assertEqual(modo, 0o600)

    def test_cargar_sin_archivo(self):
        self.assertEqual(yl.load_config(), {})

    def test_cargar_json_corrupto(self):
        yl.CONFIG_DIR.mkdir(parents=True)
        yl.CONFIG_FILE.write_text("{no es json", encoding="utf-8")
        self.assertEqual(yl.load_config(), {})


class TestUrls(unittest.TestCase):
    def test_embed_url_valida(self):
        url = yl.youtube_embed_url("aqz-KE-bpKQ")
        self.assertTrue(
            url.startswith("https://www.youtube-nocookie.com/embed/aqz-KE-bpKQ?")
        )
        self.assertIn("autoplay=1", url)

    def test_embed_url_rechaza_ids_invalidos(self):
        for invalido in ("", "corto", "aqz-KE-bpKQ/extra", "../../etc/passwd"):
            with self.subTest(invalido=invalido):
                with self.assertRaises(ValueError):
                    yl.youtube_embed_url(invalido)

    def test_hosts_permitidos(self):
        for host in ("www.youtube.com", "youtube.com", "www.youtube-nocookie.com"):
            with self.subTest(host=host):
                self.assertTrue(yl.is_allowed_host(host))

    def test_hosts_rechazados(self):
        for host in (
            "youtube.com.evil.example",
            "evil-youtube.com",
            "example.com",
            "",
            None,
        ):
            with self.subTest(host=host):
                self.assertFalse(yl.is_allowed_host(host))


if __name__ == "__main__":
    unittest.main()
