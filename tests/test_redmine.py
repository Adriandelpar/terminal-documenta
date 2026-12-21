import unittest

from terminal_documenta.redmine import a_textile

MD = """\
# Montar nginx
**Objetivo:** servir una web.

## Pasos
1. Instalar el paquete.
   ```bash
   sudo apt install nginx
   ```
   ```
   Leyendo lista de paquetes... **no** `tocar`
   ```

## Comandos útiles
- `systemctl status nginx` — ver el estado

> Revísalo antes de publicarlo.
"""


class TestTextile(unittest.TestCase):
    def setUp(self):
        self.t = a_textile(MD)

    def test_titulos(self):
        self.assertIn("h1. Montar nginx", self.t)
        self.assertIn("h2. Pasos", self.t)

    def test_negrita_y_codigo(self):
        self.assertIn("*Objetivo:* servir una web.", self.t)
        self.assertIn("* @systemctl status nginx@ — ver el estado", self.t)

    def test_listas(self):
        self.assertIn("h3. 1. Instalar el paquete.", self.t)

    def test_bloques_pre(self):
        self.assertIn('<pre><code class="bash">\nsudo apt install nginx\n</code></pre>', self.t)
        # Dentro de <pre> no se convierte nada.
        self.assertIn("<pre>\nLeyendo lista de paquetes... **no** `tocar`\n</pre>", self.t)

    def test_cita(self):
        self.assertIn("bq. Revísalo antes de publicarlo.", self.t)

    def test_sin_restos_markdown(self):
        self.assertNotIn("```", self.t)
        self.assertNotIn("## ", self.t)


if __name__ == "__main__":
    unittest.main()
