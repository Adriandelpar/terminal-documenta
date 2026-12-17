"""Convierte la grabación cruda de `script` en pasos limpios."""
import base64
import re
from dataclasses import dataclass

_MARCA = re.compile(r"\x1b\]7770;([CE]);([^\x07]*)\x07")
_OSC = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
_CSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_ESC = re.compile(r"\x1b[@-Z\\-_]")
_CONTROL = re.compile(r"[\x00-\x07\x0b-\x1f\x7f]")
_PANTALLA_COMPLETA = "\x1b[?1049h"


@dataclass
class Paso:
    comando: str
    cwd: str
    salida: str
    codigo: int | None


def _b64(s: str) -> str:
    return base64.b64decode(s).decode("utf-8", "replace")


def _linea(linea: str) -> str:
    """Aplica \\r y retrocesos como lo haría el terminal."""
    buf: list[str] = []
    pos = 0
    for ch in linea:
        if ch == "\r":
            pos = 0
        elif ch == "\b":
            pos = max(0, pos - 1)
        else:
            if pos < len(buf):
                buf[pos] = ch
            else:
                buf.append(ch)
            pos += 1
    return "".join(buf).rstrip()


def limpiar(texto: str) -> str:
    texto = _ESC.sub("", _CSI.sub("", _OSC.sub("", texto)))
    lineas = [_CONTROL.sub("", _linea(l)) for l in texto.split("\n")]
    return "\n".join(lineas).strip("\n")


def recortar(texto: str, max_lineas: int = 60, cabeza: int = 30, cola: int = 20) -> str:
    lineas = texto.split("\n")
    if len(lineas) <= max_lineas:
        return texto
    omitidas = len(lineas) - cabeza - cola
    return "\n".join(lineas[:cabeza] + [f"[… {omitidas} líneas omitidas …]"] + lineas[-cola:])


def _salida(cruda: str) -> str:
    if _PANTALLA_COMPLETA in cruda:
        return "[programa interactivo]"
    return limpiar(cruda)


def parse(raw: bytes) -> list[Paso]:
    texto = raw.decode("utf-8", "replace")
    pasos: list[Paso] = []
    abierto: tuple[str, str, int] | None = None  # (comando, cwd, inicio de la salida)
    for m in _MARCA.finditer(texto):
        tipo, datos = m.groups()
        if abierto:
            comando, cwd, inicio = abierto
            codigo = int(datos) if tipo == "E" and datos.lstrip("-").isdigit() else None
            pasos.append(Paso(comando, cwd, _salida(texto[inicio:m.start()]), codigo))
            abierto = None
        if tipo == "C":
            cmd, _, cwd = datos.partition(";")
            abierto = (_b64(cmd), _b64(cwd), m.end())
    if abierto:
        comando, cwd, inicio = abierto
        pasos.append(Paso(comando, cwd, _salida(texto[inicio:]), None))
    # El `exit` que cierra la grabación no es un paso (y su "salida" es el pie de `script`).
    if pasos and pasos[-1].comando.strip() in ("exit", "logout"):
        pasos.pop()
    return pasos
