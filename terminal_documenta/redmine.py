"""Convierte el Markdown que genera td a Textile de Redmine (h2., <pre>, @código@)."""
import re

_FENCE = re.compile(r"^(\s*)```(\w*)\s*$")


def _inline(s: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"*\1*", s)
    return re.sub(r"`([^`]+)`", r"@\1@", s)


def a_textile(md: str) -> str:
    out: list[str] = []
    lineas = iter(md.split("\n"))
    for linea in lineas:
        m = _FENCE.match(linea)
        if m:  # bloque de código: se copia tal cual dentro de <pre>
            sangria, lang = len(m.group(1)), m.group(2)
            cuerpo = []
            for l in lineas:
                if _FENCE.match(l):
                    break
                cuerpo.append(l[sangria:] if l[:sangria].isspace() else l.lstrip())
            abre, cierra = (f'<pre><code class="{lang}">', "</code></pre>") if lang else ("<pre>", "</pre>")
            out += ["", abre, *cuerpo, cierra, ""]
            continue
        s = linea.strip()
        if h := re.match(r"^(#{1,6})\s+(.*)", s):
            out += ["", f"h{len(h.group(1))}. {_inline(h.group(2))}", ""]
        elif n := re.match(r"^(\d+)\.\s+(.*)", s):
            # Cada paso como h3.: una lista numerada de Textile se reinicia tras cada <pre>.
            out += ["", f"h3. {n.group(1)}. {_inline(n.group(2))}", ""]
        elif v := re.match(r"^[-*]\s+(.*)", s):
            out.append(f"* {_inline(v.group(1))}")
        elif s.startswith(">"):
            out += ["", f"bq. {_inline(s.lstrip('> '))}", ""]
        else:
            out.append(_inline(s))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
