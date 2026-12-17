"""Prepara los pasos y le pide a Claude (vía `claude -p`) el documento."""
import os
import subprocess

from .parse import Paso, recortar
from .redact import redact

_INSTRUCCIONES = """\
Eres un técnico de sistemas que documenta lo que ha hecho en la terminal. Abajo tienes
la grabación de una sesión, paso a paso (comando, carpeta, código de salida y salida).
Escribe la documentación en Markdown, en español, siguiendo estas reglas:

- Usa SOLO lo que hay en la grabación. No inventes comandos, salidas, versiones ni rutas.
- Descarta el ruido: errores al teclear, comandos de mirar (ls, cd, pwd, clear, history)
  salvo que aporten algo, y repeticiones.
- Un comando con código distinto de 0 es un fallo. Si después se arregló, va a
  «Problemas y solución» con el error real (cita la línea clave), la causa probable y los
  comandos que lo arreglaron. Si no se arregló, dilo.
- En «Pasos» deja solo el camino que funcionó: una frase con el porqué, el comando en un
  bloque ```bash y debajo la parte significativa de la salida real en un bloque ```.
  Puedes recortar la salida, nunca reescribirla.
- Deja [REDACTADO] tal cual.
- Responde solo con el Markdown, sin introducción ni despedida.

Formato:

# <título>
**Objetivo:** <una sola frase>
**Fecha:** <fecha> · **Máquina:** <máquina>

## Pasos
1. <porqué>
   ```bash
   <comando>
   ```
   ```
   <salida>
   ```

## Problemas y solución
- **Error:** … → **Causa:** … → **Solución:** …

## Comandos útiles
- `<comando>` — <para qué sirve>
"""

# Comandos que abren otra shell: su salida es toda una sesión, se recorta menos.
_SHELLS_REMOTAS = {"ssh", "vagrant", "multipass", "lxc", "kubectl"}


def _bloque(n: int, p: Paso) -> str:
    primera = p.comando.split()[0] if p.comando.split() else ""
    limite = 400 if primera in _SHELLS_REMOTAS else 60
    salida = recortar(redact(p.salida), max_lineas=limite, cabeza=limite // 2, cola=limite // 3)
    codigo = "desconocido" if p.codigo is None else p.codigo
    return (f"### Paso {n}\n$ {redact(p.comando)}\n(carpeta: {p.cwd} · código: {codigo})\n"
            f"```\n{salida}\n```\n")


def construir_prompt(titulo: str, pasos: list[Paso], fecha: str = "", maquina: str = "") -> str:
    cuerpo = "\n".join(_bloque(i, p) for i, p in enumerate(pasos, 1))
    return (f"{_INSTRUCCIONES}\n---\nTítulo: {titulo}\nFecha: {fecha}\nMáquina: {maquina}\n\n"
            f"## Grabación\n\n{cuerpo}")


def pasos_md(titulo: str, pasos: list[Paso]) -> str:
    """Documento sin IA: los pasos limpios, para no perder nada si Claude falla."""
    partes = [f"# {titulo} (pasos sin procesar)\n"]
    for i, p in enumerate(pasos, 1):
        salida = recortar(redact(p.salida))
        codigo = "?" if p.codigo is None else p.codigo
        partes.append(f"{i}. código {codigo} · `{p.cwd}`\n   ```bash\n   {redact(p.comando)}\n   ```\n"
                      f"   ```\n{salida}\n   ```\n")
    return "\n".join(partes)


def generar(prompt: str) -> str:
    modelo = os.environ.get("TD_MODELO", "sonnet")
    try:
        r = subprocess.run(["claude", "-p", "--model", modelo], input=prompt,
                           capture_output=True, text=True, timeout=600)
    except FileNotFoundError:
        raise RuntimeError("no encuentro el comando `claude` (Claude Code)")
    except subprocess.TimeoutExpired:
        raise RuntimeError("Claude tardó más de 10 minutos")
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(f"`claude -p` falló: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip() + "\n"
