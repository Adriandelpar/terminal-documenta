import unittest

from terminal_documenta.redact import redact

R = "[REDACTADO]"


class TestRedact(unittest.TestCase):
    def test_export_token(self):
        self.assertEqual(redact("export GH_TOKEN=abc123"), f"export GH_TOKEN={R}")

    def test_mysql_password_pegada(self):
        out = redact("mysql -u root -pS3cret")
        self.assertNotIn("S3cret", out)
        self.assertIn("mysql -u root", out)

    def test_password_flag(self):
        self.assertNotIn("hunter2", redact("tool --password hunter2 --user a"))
        self.assertNotIn("hunter2", redact("tool --password=hunter2"))

    def test_bearer(self):
        out = redact('curl -H "Authorization: Bearer xyz.abc"')
        self.assertNotIn("xyz", out)

    def test_prefijos_conocidos(self):
        for s in ["AKIAABCDEFGHIJKLMNOP", "ghp_" + "a" * 36, "sk-" + "b" * 24,
                  "eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl", "xoxb-123-456-abc"]:
            self.assertNotIn(s, redact(f"valor {s} fin"), s)

    def test_clave_privada(self):
        txt = ("antes\n-----BEGIN OPENSSH PRIVATE KEY-----\nAAAAB3Nza\nC1yc2E\n"
               "-----END OPENSSH PRIVATE KEY-----\ndespues")
        self.assertEqual(redact(txt), f"antes\n{R}\ndespues")

    def test_env_en_salida(self):
        txt = "APP=web\nDB_PASSWORD=hola\nPORT=80"
        out = redact(txt)
        self.assertNotIn("hola", out)
        self.assertIn("APP=web", out)
        self.assertIn("PORT=80", out)

    def test_yaml_json(self):
        self.assertNotIn("p4ss", redact("password: p4ss"))
        self.assertNotIn("p4ss", redact('"api_key": "p4ss"'))

    def test_intacto(self):
        for s in ["ls -la", "sudo systemctl restart nginx", "ssh-keygen -t ed25519",
                  "Password:", "cat id_rsa.pub"]:
            self.assertEqual(redact(s), s)


if __name__ == "__main__":
    unittest.main()
