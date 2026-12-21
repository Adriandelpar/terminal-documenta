"""td: graba tu sesión de terminal y conviértela en documentación."""
import argparse
import os
import re
import socket
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from . import ia
from .parse import parse
from .redmine import a_textile

HOOKS = Path(__file__).with_name("hooks.zsh")


def _sesiones() -> Path:
    base = os.environ.get("TD_DATOS") or Path.home() / ".local/share/td"
    return Path(base) / "sesiones"


def _salida() -> Path:
    return Path(os.environ.get("TD_SALIDA") or Path.home() / "Documentos/td")


def slug(titulo: str) -> str:
    s = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "sesion"


def nueva_sesion(titulo: str) -> Path:
    d = _sesiones() / f"{datetime.now():%Y%m%d-%H%M}-{slug(titulo)}"
    d.mkdir(parents=True, mode=0o700)
    (d / "titulo.txt").write_text(titulo + "\n")
    z = d / "zdotdir"
    z.mkdir(mode=0o700)
    # ZDOTDIR debe seguir apuntando aquí al salir del .zshenv, o zsh no leerá nuestro .zshrc.
    (z / ".zshenv").write_text(
        '_td_z=$ZDOTDIR; ZDOTDIR=$HOME\n[[ -f $HOME/.zshenv ]] && source $HOME/.zshenv\nZDOTDIR=$_td_z\n')
    (z / ".zshrc").write_text(f"source '{HOOKS}'\n")
    return d


def ultima_sesion() -> Path | None:
    base = _sesiones()
    todas = sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
    return todas[-1] if todas else None


def _buscar(nombre: str | None) -> Path:
    if not nombre:
        d = ultima_sesion()
    elif Path(nombre).is_dir():
        d = Path(nombre)
    else:
        coinciden = sorted(p for p in _sesiones().glob(f"*{nombre}*") if p.is_dir())
        d = coinciden[-1] if coinciden else None
    if not d:
        sys.exit("td: no encuentro esa sesión (mira `td list`)")
    return d


def cmd_start(a) -> None:
    if os.environ.get("TD_SESION"):
        sys.exit("td: ya estás grabando (escribe `exit` para terminar esa sesión)")
    d = nueva_sesion(a.titulo)
    raw = d / "raw.log"
    raw.touch(mode=0o600)
    env = dict(os.environ, ZDOTDIR=str(d / "zdotdir"), TD_SESION=str(d))
    print(f"● Grabando «{a.titulo}». Escribe `exit` para terminar y generar el documento.")
    subprocess.run(["script", "-q", "-f", "-O", str(raw), "-c", "zsh -i"], env=env)
    print("■ Grabación terminada.")
    _generar(d, a.redmine)


def _generar(d: Path, redmine: bool = False) -> None:
    titulo = (d / "titulo.txt").read_text().strip()
    pasos = parse((d / "raw.log").read_bytes())
    if not pasos:
        print("td: la sesión no tiene comandos; no genero nada.")
        return
    fecha = datetime.strptime(d.name[:13], "%Y%m%d-%H%M").strftime("%Y-%m-%d")
    prompt = ia.construir_prompt(titulo, pasos, fecha, socket.gethostname())
    print(f"… Generando el documento con Claude ({len(pasos)} comandos)…")
    try:
        md = ia.generar(prompt)
    except RuntimeError as e:
        (d / "pasos.md").write_text(ia.pasos_md(titulo, pasos))
        sys.exit(f"td: {e}\n    Guardé los pasos sin procesar en {d / 'pasos.md'}. "
                 f"Reinténtalo con `td gen {d.name}`.")
    md += "\n> Generado con Terminal Documenta. Revísalo antes de publicarlo: puede quedar algún dato sensible.\n"
    (d / "documento.md").write_text(md)
    out = _salida()
    out.mkdir(parents=True, exist_ok=True)
    destino = out / f"{fecha}-{slug(titulo)}.md"
    destino.write_text(md)
    print(f"✓ {destino}")
    if redmine:
        _textile(md, destino)


def _textile(md: str, destino: Path) -> None:
    t = destino.with_suffix(".textile")
    t.write_text(a_textile(md))
    print(f"✓ {t}  (formato Redmine: copia y pega)")


def cmd_gen(a) -> None:
    _generar(_buscar(a.sesion), a.redmine)


def cmd_redmine(a) -> None:
    d = _buscar(a.sesion)
    doc = d / "documento.md"
    if not doc.exists():
        sys.exit(f"td: {d.name} aún no tiene documento; genera uno con `td gen {d.name}`")
    titulo = (d / "titulo.txt").read_text().strip()
    fecha = datetime.strptime(d.name[:13], "%Y%m%d-%H%M").strftime("%Y-%m-%d")
    out = _salida()
    out.mkdir(parents=True, exist_ok=True)
    _textile(doc.read_text(), out / f"{fecha}-{slug(titulo)}.md")


def cmd_list(a) -> None:
    base = _sesiones()
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        if d.is_dir():
            marca = "✓" if (d / "documento.md").exists() else "·"
            print(f"{marca} {d.name}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="td", description=__doc__)
    sub = p.add_subparsers(dest="orden", required=True)
    s = sub.add_parser("start", help="empieza a grabar (termina con `exit`)")
    s.add_argument("titulo", help="qué vas a hacer, p. ej. \"montar nginx\"")
    s.add_argument("--redmine", action="store_true", help="genera también la versión Textile para Redmine")
    s.set_defaults(f=cmd_start)
    g = sub.add_parser("gen", help="(re)genera el documento de una sesión")
    g.add_argument("sesion", nargs="?", help="nombre o parte del nombre; por defecto la última")
    g.add_argument("--redmine", action="store_true", help="genera también la versión Textile para Redmine")
    g.set_defaults(f=cmd_gen)
    r = sub.add_parser("redmine", help="convierte a formato Redmine un documento ya generado (sin IA)")
    r.add_argument("sesion", nargs="?", help="nombre o parte del nombre; por defecto la última")
    r.set_defaults(f=cmd_redmine)
    sub.add_parser("list", help="lista las sesiones grabadas").set_defaults(f=cmd_list)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
