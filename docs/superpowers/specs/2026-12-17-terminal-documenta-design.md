# Terminal Documenta — diseño v1

Fecha: 2026-12-17 · Autor: Adrián (con Claude)

## Para qué

Grabar lo que se hace en la terminal mientras se monta algo (un servidor, un despliegue, una práctica) y, al acabar, que una IA lo convierta en documentación Markdown limpia: pasos, comandos útiles, problemas que salieron y cómo se resolvieron, sin el ruido (typos, `ls` de mirar, intentos repetidos).

Para Adrián (trabajo DevOps, prácticas de ASIR, proyectos) y para cualquiera que monte servidores: se publicará en GitHub.

Lección del proyecto anterior: primera versión **usable en 1–2 semanas**, avances visibles, nada de pulido infinito.

## Objetivos v1

- `td start "título"` abre una zsh grabada; `exit` la cierra y genera el documento.
- Cada comando queda registrado con su salida, carpeta y código de salida.
- Los secretos se quitan **antes** de enviar nada a la IA.
- Documento en Markdown, en español, con salidas reales debajo de cada comando.
- Coste cero aparte del plan que ya paga: usa `claude -p` (Claude Code).
- Algún test de las partes con lógica (parseo, limpieza, secretos).

## No-objetivos (v1)

- Exportar a Notion u Obsidian (extra futuro; el Markdown ya se pega).
- bash, fish u otras shells.
- Otros proveedores de IA (API de pago, Ollama). Se deja el punto de enganche, nada más.
- Interfaz gráfica, TUI, edición del documento dentro de la herramienta.

## Anti-objetivos (fallo aunque funcione)

- Que un secreto llegue a la IA o al documento.
- Que la IA invente comandos o salidas que no están en la grabación.
- Que la shell grabada se note más lenta o distinta de la normal.

## Enfoques considerados

| Enfoque | Qué tiene | Por qué no / sí |
|---|---|---|
| A. Solo `script` | Graba todo lo que sale en pantalla | Texto sucio; la IA tiene que adivinar dónde empieza cada comando y si falló |
| **B. `script` + hooks de zsh** (elegido) | Como A, más marcas invisibles con comando, carpeta y código de salida | Pasos separados y fallos detectables → sale bien «Problemas resueltos». Algo más de código; solo zsh |
| C. asciinema | Grabación en otro formato | Hay que instalarlo y no aporta nada sobre B |

Adrián eligió B.

## Cómo funciona

### Grabación

1. `td start "montar nginx"` crea `~/.local/share/td/sesiones/AAAAMMDD-HHMM-montar-nginx/` (permisos 700) y un `ZDOTDIR` temporal cuyo `.zshrc` hace `source ~/.zshrc` (oh-my-zsh incluido) y luego añade dos hooks con `add-zsh-hook`:
   - `preexec`: emite una secuencia OSC invisible `ESC ] 7770 ; C ; <base64 del comando> ; <base64 del cwd> BEL`.
   - `precmd`: emite `ESC ] 7770 ; E ; <código de salida> BEL`.
   - El prompt se marca con `(td)` para saber que se está grabando.
2. Se lanza `script -q -f -O <sesion>/raw.log -c "zsh -i"` con `ZDOTDIR` y `TD_SESION` en el entorno. El terminal (GNOME Terminal) ignora las OSC desconocidas; `script` las guarda.
3. Al salir (`exit` o Ctrl-D) se genera el documento automáticamente. `td gen <sesion>` lo regenera.

### Parseo (`parse.py`)

- Trocea `raw.log` por las marcas → lista de pasos `{comando, cwd, salida, codigo}`.
- Limpia la salida: quita ANSI/OSC, aplica `\r` y retrocesos como lo haría el terminal.
- Programas a pantalla completa (detectados por `ESC[?1049h`: vim, nano, top, less) → la salida se sustituye por `[programa interactivo]`.
- Salidas largas (más de 60 líneas) → primeras 30 + `[… N líneas omitidas …]` + últimas 20.

### Secretos (`redact.py`)

Se aplica a comandos y salidas antes de construir el prompt. Sustituye por `[REDACTADO]`:
- `password=`, `passwd=`, `secret=`, `token=`, `api_key=` (y variantes `--password x`, `-p<pass>` de mysql).
- `export ALGO_(TOKEN|SECRET|PASSWORD|PASS|KEY)=…`.
- `Authorization: Bearer …`, `Basic …`.
- Prefijos conocidos: `AKIA…` (AWS), `ghp_`/`github_pat_`, `sk-…`, `xox[bp]-` (Slack), JWT (`eyJ….….…`).
- Bloques `-----BEGIN … PRIVATE KEY-----` … `END`.
- La grabación cruda queda solo en local con permisos 600. El documento lleva una línea recordando revisarlo antes de publicarlo.

### IA (`ia.py`)

- `claude -p --model sonnet` con el prompt por stdin; devuelve Markdown. Modelo configurable con `TD_MODELO`.
- El prompt incluye los pasos ya limpios como bloques numerados (comando, cwd, código, salida) y las reglas: no inventar nada que no esté en la grabación, descartar ruido (typos, `ls`/`cd`/`clear` de mirar, repeticiones), y convertir «falló → cambio → funcionó» en un problema resuelto.
- Si `claude` no está o falla: se guarda `pasos.md` (los pasos limpios sin IA) para no perder nada, y se avisa.

### Formato del documento

```markdown
# <Título>
**Objetivo:** una frase.
**Fecha:** … · **Máquina:** …

## Pasos
1. Explicación corta del porqué.
   ```bash
   comando
   ```
   ```
   salida real (recortada si es larga)
   ```

## Problemas y solución
- **Error:** … → **Causa:** … → **Solución:** …

## Comandos útiles
- `comando` — para qué sirve
```

Salida por defecto en `~/Documentos/td/AAAA-MM-DD-<titulo>.md` (configurable con `TD_SALIDA`). Además se guarda una copia en la carpeta de la sesión.

## Comandos de la v1

- `td start "título"` — graba; al salir, genera.
- `td gen [sesion]` — (re)genera el documento de la última sesión o de la indicada.
- `td list` — lista las sesiones grabadas.

## Técnica

- Python 3.13 solo con la biblioteca estándar (sin dependencias). Paquete `terminal_documenta/` con `cli.py`, `parse.py`, `redact.py`, `ia.py` y el fichero `hooks.zsh`.
- Instalación: `pipx install .` o `pip install --user .` → comando `td`.
- Tests con `unittest` (stdlib): parseo de marcas, limpieza ANSI/`\r`, recorte, secretos. Una grabación de ejemplo real como fixture.
- Licencia MIT, README en español.

## Decisiones tomadas por Claude (corregibles)

- Nombre del comando `td`, carpeta de salida `~/Documentos/td/`, modelo `sonnet`.
- Generar automáticamente al salir en vez de preguntar.
- Umbral de recorte de salidas: 60 líneas.
- Documento en español.

## Queda para quien lo construya

- Las expresiones regulares exactas de secretos (con tests).
- El texto exacto del prompt.
