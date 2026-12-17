"""Quita secretos de un texto antes de que salga del equipo."""
import re

R = "[REDACTADO]"

_NOMBRE = r"[\w.-]*(?:pass(?:word|wd)?|secret|token|api[_-]?key|private[_-]?key|access[_-]?key|_key)[\w.-]*"

# (patrón, reemplazo). El orden importa: los bloques grandes primero.
_REGLAS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), R),
    # clave=valor, clave: valor, "clave": "valor" (variables, .env, YAML, JSON)
    (re.compile(rf"(?i)(\b{_NOMBRE}[\"']?[ \t]*[=:][ \t]*[\"']?)[^\s\"',]+"), rf"\1{R}"),
    # --password valor / --token=valor
    (re.compile(r"(?i)(--?(?:password|passwd|pass|token|secret)[= ])\S+"), rf"\1{R}"),
    # mysql -pSECRETO (contraseña pegada al -p)
    (re.compile(r"(\b(?:mysql\w*|mariadb\w*)\b[^\n]*?\s-p)(\S+)"), rf"\1{R}"),
    (re.compile(r"(?i)\b((?:Bearer|Basic)\s+)[\w.~+/=-]+"), rf"\1{R}"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), R),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w+)"), R),
    (re.compile(r"\bsk-[\w-]{20,}"), R),
    (re.compile(r"\bxox[abpr]-[\w-]+"), R),
    (re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+"), R),
]


def redact(texto: str) -> str:
    for patron, reemplazo in _REGLAS:
        texto = patron.sub(reemplazo, texto)
    return texto
