import base64
import unittest

from terminal_documenta.parse import Paso, limpiar, parse, recortar


def b64(s):
    return base64.b64encode(s.encode()).decode()


def C(cmd, cwd="/home/u"):
    return f"\x1b]7770;C;{b64(cmd)};{b64(cwd)}\x07"


def E(code):
    return f"\x1b]7770;E;{code}\x07"


PROMPT = "\x1b[32m(td) u@ares\x1b[0m ~ % "


class TestParse(unittest.TestCase):
    def test_dos_pasos(self):
        raw = (PROMPT + "echo hola\r\n" + C("echo hola") + "hola\r\n" + E(0) + PROMPT
               + "false\r\n" + C("false", "/tmp") + E(1) + PROMPT + "exit\r\n")
        pasos = parse(raw.encode())
        self.assertEqual(pasos, [Paso("echo hola", "/home/u", "hola", 0),
                                 Paso("false", "/tmp", "", 1)])

    def test_prompt_no_entra_en_salida(self):
        raw = C("ls") + "a  b\r\n" + E(0) + PROMPT + "otra cosa escrita"
        self.assertEqual(parse(raw.encode())[0].salida, "a  b")

    def test_sin_E_final(self):
        raw = C("sleep 1") + "algo\r\n"
        self.assertIsNone(parse(raw.encode())[0].codigo)

    def test_exit_final_no_cuenta(self):
        raw = C("ls") + "a\r\n" + E(0) + C("exit") + "Script terminado\r\n"
        self.assertEqual([p.comando for p in parse(raw.encode())], ["ls"])

    def test_sin_marcas(self):
        self.assertEqual(parse(b"solo texto"), [])

    def test_programa_interactivo(self):
        raw = C("vim f") + "\x1b[?1049h basura \x1b[?1049l" + E(0)
        self.assertEqual(parse(raw.encode())[0].salida, "[programa interactivo]")

    def test_utf8_roto_no_peta(self):
        raw = C("cat x").encode() + b"\xff\xfeok\r\n" + E(0).encode()
        self.assertIn("ok", parse(raw)[0].salida)


class TestLimpiar(unittest.TestCase):
    def test_ansi(self):
        self.assertEqual(limpiar("\x1b[1;31mrojo\x1b[0m"), "rojo")

    def test_retorno_carro(self):
        self.assertEqual(limpiar("10%\r50%\r100%\r\n"), "100%")

    def test_retroceso(self):
        self.assertEqual(limpiar("ab\bc"), "ac")


class TestRecortar(unittest.TestCase):
    def test_corto_intacto(self):
        t = "\n".join(map(str, range(60)))
        self.assertEqual(recortar(t), t)

    def test_largo(self):
        lineas = recortar("\n".join(map(str, range(100)))).split("\n")
        self.assertEqual(len(lineas), 51)
        self.assertEqual(lineas[30], "[… 50 líneas omitidas …]")
        self.assertEqual(lineas[0], "0")
        self.assertEqual(lineas[-1], "99")


if __name__ == "__main__":
    unittest.main()
