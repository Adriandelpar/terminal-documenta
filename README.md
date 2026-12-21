# Terminal Documenta (`td`)

Graba lo que haces en la terminal y, al terminar, la IA lo convierte en documentación Markdown limpia: pasos, comandos útiles y los problemas que salieron con su solución. Los errores al teclear, los `ls` para mirar y los intentos repetidos se descartan.

```
$ td start "montar nginx en vm1"
● Grabando «montar nginx en vm1». Escribe `exit` para terminar y generar el documento.
(td) $ sudo apt install nginx
(td) $ ...
(td) $ exit
■ Grabación terminada.
… Generando el documento con Claude (14 comandos)…
✓ ~/Documentos/td/2026-12-17-montar-nginx-en-vm1.md
```

## Cómo funciona

1. `td start` abre tu zsh de siempre (con tu `.zshrc`) dentro de `script`, que guarda todo lo que sale en pantalla.
2. Dos hooks de zsh (`preexec`/`precmd`) dejan marcas invisibles (OSC 7770) con cada comando, su carpeta y su código de salida.
3. Al salir, `td` trocea la grabación en pasos, limpia colores y barras de progreso, recorta las salidas largas y **quita los secretos**.
4. Se lo pasa a `claude -p` (Claude Code), que escribe el documento siguiendo un formato fijo.

## Requisitos

- Linux con `script` (util-linux) y zsh.
- Python ≥ 3.11 (sin dependencias).
- [Claude Code](https://claude.com/claude-code) con sesión iniciada: usa tu plan, sin coste por uso aparte.

## Instalación

```bash
git clone https://github.com/Adriandelpar/terminal-documenta
python3 -m venv ~/.local/share/td-venv
~/.local/share/td-venv/bin/pip install -e terminal-documenta
ln -s ~/.local/share/td-venv/bin/td ~/.local/bin/td
```

## Uso

| Comando | Qué hace |
|---|---|
| `td start "título"` | Empieza a grabar. `exit` (o Ctrl-D) termina y genera el documento. |
| `td gen [sesión]` | Vuelve a generar el documento (por defecto, de la última sesión). |
| `td redmine [sesión]` | Convierte el documento a formato Redmine (Textile: `h2.`, `h3.`, `<pre>`, `@código@`) para copiar y pegar. Sin IA. |
| `td list` | Lista las sesiones (`✓` = ya tiene documento). |

`td start --redmine` y `td gen --redmine` generan a la vez el `.md` y el `.textile`.

Variables opcionales:

- `TD_SALIDA`: carpeta de los documentos (por defecto `~/Documentos/td`).
- `TD_MODELO`: modelo de Claude (por defecto `sonnet`).
- `TD_DATOS`: dónde se guardan las grabaciones (por defecto `~/.local/share/td`).

## Privacidad

- La grabación cruda se queda en tu equipo (`~/.local/share/td/sesiones/`, permisos 700/600).
- Antes de enviar nada a la IA se sustituyen por `[REDACTADO]`: variables `*_TOKEN`/`*_PASSWORD`/`*_SECRET`/`*_KEY`, `password=`/`token:` (también en `.env`, YAML y JSON), `--password x`, `mysql -pX`, cabeceras `Bearer`/`Basic`, claves AWS, tokens de GitHub, OpenAI y Slack, JWT y bloques de clave privada.
- Ningún filtro es perfecto: **revisa el documento antes de publicarlo**.
- Lo que escribes a ciegas (la contraseña de `sudo`) no sale en pantalla y no se graba.

## Limitaciones de la v1

- Solo zsh.
- Dentro de `ssh`, la sesión remota cuenta como un único paso (su salida se recorta menos).
- `vim`, `nano`, `top`, `less`… aparecen como `[programa interactivo]`.

## Desarrollo

```bash
python3 -m unittest -v
```

Licencia MIT.
