import unittest

from terminal_documenta.cli import slug
from terminal_documenta.ia import construir_prompt, pasos_md
from terminal_documenta.parse import Paso

PASOS = [
    Paso("sudo systemctl start nginx", "/etc", "Job for nginx.service failed.", 1),
    Paso("export API_TOKEN=supersecreto", "/root", "", 0),
    Paso("cat .env", "/srv", "DB_PASSWORD=otrosecreto", 0),
    Paso("sleep 5", "/srv", "", None),
]


class TestPrompt(unittest.TestCase):
    def test_contiene_pasos_y_codigos(self):
        p = construir_prompt("nginx", PASOS, "2026-12-17", "ares")
        self.assertIn("$ sudo systemctl start nginx", p)
        self.assertIn("código: 1", p)
        self.assertIn("código: desconocido", p)
        self.assertIn("Máquina: ares", p)

    def test_sin_secretos(self):
        for texto in (construir_prompt("x", PASOS), pasos_md("x", PASOS)):
            self.assertNotIn("supersecreto", texto)
            self.assertNotIn("otrosecreto", texto)

    def test_ssh_se_recorta_menos(self):
        larga = "\n".join(map(str, range(200)))
        p = construir_prompt("x", [Paso("ssh vm1", "/", larga, 0), Paso("cat log", "/", larga, 0)])
        self.assertEqual(p.count("líneas omitidas"), 1)


class TestSlug(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(slug("Montar Nginx en VM1!"), "montar-nginx-en-vm1")
        self.assertEqual(slug("Configuración DNS"), "configuracion-dns")
        self.assertEqual(slug("¡¡!!"), "sesion")


if __name__ == "__main__":
    unittest.main()
