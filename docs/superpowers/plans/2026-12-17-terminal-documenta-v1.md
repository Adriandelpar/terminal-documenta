# Terminal Documenta v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** comando `td` que graba una sesión de zsh y la convierte en documentación Markdown con `claude -p`.

**Architecture:** `td start` lanza `script` sobre una zsh cuyo `.zshrc` (vía `ZDOTDIR` temporal) carga el del usuario y añade hooks que emiten marcas OSC 7770. Al salir, `parse` trocea `raw.log` en pasos limpios, `redact` quita secretos, `ia` construye el prompt y llama a `claude -p`.

**Tech Stack:** Python 3.13 stdlib, util-linux `script`, zsh, Claude Code CLI. Tests con `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-17-terminal-documenta-design.md`

## Global Constraints

- Sin dependencias externas de Python.
- Marcas: `ESC ] 7770 ; C ; <b64 cmd> ; <b64 cwd> BEL` (preexec) y `ESC ] 7770 ; E ; <código> BEL` (precmd).
- Sesiones en `~/.local/share/td/sesiones/AAAAMMDD-HHMM-<slug>/` (700); `raw.log` 600.
- Salida en `~/Documentos/td/AAAA-MM-DD-<slug>.md` (env `TD_SALIDA`), modelo `sonnet` (env `TD_MODELO`).
- Recorte: >60 líneas → 30 primeras + `[… N líneas omitidas …]` + 20 últimas.
- Texto visible para el usuario en español.

## Review Focus

- Comando que no termina en precmd (última línea antes de `exit`): el paso debe salir con código `None`, no perderse.
- Salida con `\r` (barras de progreso de `apt`, `curl`): quedarse con el último estado de la línea.
- Secretos dentro de la salida (no solo en el comando), p. ej. `cat .env`.
- Sesión vacía (`td start` y `exit` sin comandos): no llamar a la IA, avisar.
- `claude` ausente o con error: guardar `pasos.md` y salir con mensaje, sin traza.

---

### Task 1: Esqueleto + `redact`

**Files:** Create `pyproject.toml`, `terminal_documenta/__init__.py`, `terminal_documenta/redact.py`, `tests/test_redact.py`, `.gitignore`, `LICENSE` (MIT).

**Interfaces:** Produces `redact(texto: str) -> str`.

- [ ] Tests: `export GH_TOKEN=abc123` → `export GH_TOKEN=[REDACTADO]`; `mysql -u root -pS3cret` → sin `S3cret`; `curl -H "Authorization: Bearer xyz"` → sin `xyz`; `AKIAABCDEFGHIJKLMNOP`, `ghp_` + 36 chars, `sk-` + 20+ chars, JWT `eyJa.eyJb.c` → redactados; bloque `-----BEGIN OPENSSH PRIVATE KEY-----…END…-----` → una línea `[REDACTADO]`; `DB_PASSWORD=hola` dentro de un texto multilínea (salida de `cat .env`) → redactado; `ls -la` intacto.
- [ ] Run `python3 -m unittest -v` → FAIL. Implementar con lista de regex. → PASS. Commit.

### Task 2: `parse`

**Files:** Create `terminal_documenta/parse.py`, `tests/test_parse.py`.

**Interfaces:** Produces `@dataclass Paso(comando: str, cwd: str, salida: str, codigo: int | None)`; `parse(raw: bytes) -> list[Paso]`; `limpiar(texto: str) -> str`; `recortar(texto: str, max_lineas=60, cabeza=30, cola=20) -> str`.

- [ ] Tests: raw con dos marcas C/E → 2 pasos con comando, cwd y código correctos; ANSI de color quitado; `"10%\r50%\r100%\n"` → `"100%"`; `"ab\bc"` → `"ac"`; salida con `\x1b[?1049h` → `"[programa interactivo]"`; comando sin E final → `codigo is None`; 100 líneas → 51 líneas con `[… 50 líneas omitidas …]`; raw sin marcas → `[]`; el eco del prompt tras la salida (texto después de la marca E) no entra en la salida.
- [ ] FAIL → implementar → PASS. Commit.

### Task 3: Grabación (`hooks.zsh` + `td start` / `td list`)

**Files:** Create `terminal_documenta/hooks.zsh`, `terminal_documenta/cli.py` (`main()`), entry point `td = terminal_documenta.cli:main` en `pyproject.toml`.

**Interfaces:** Consumes nada aún. Produces `nueva_sesion(titulo: str) -> Path`, `ultima_sesion() -> Path | None`, `slug(titulo: str) -> str`.

- [ ] Test `slug("Montar Nginx en VM1!") == "montar-nginx-en-vm1"`.
- [ ] `hooks.zsh`: `source $HOME/.zshrc`, `add-zsh-hook preexec`/`precmd` con `printf` de las marcas, `PROMPT="(td) $PROMPT"`.
- [ ] `td start`: crea sesión + `ZDOTDIR` temporal con `.zshrc` que hace `source <ruta hooks.zsh>`; `subprocess.run(["script","-q","-f","-O",raw,"-c","zsh -i"], env=…)`; luego llama a generar (Task 4).
- [ ] Prueba manual: `td start prueba`, `echo hola`, `false`, `exit` → `raw.log` contiene ambas marcas. Commit.

### Task 4: `ia` + `td gen`

**Files:** Create `terminal_documenta/ia.py`, `tests/test_ia.py`; modify `cli.py`.

**Interfaces:** Consumes `parse`, `redact`, `recortar`. Produces `construir_prompt(titulo: str, pasos: list[Paso]) -> str`, `pasos_md(pasos) -> str`, `generar(titulo: str, pasos) -> str` (lanza `RuntimeError` si `claude` falla).

- [ ] Tests: prompt contiene cada comando y `código: 1` del paso fallido; prompt nunca contiene un secreto presente en un paso (redact aplicado dentro); `pasos_md` incluye bloques ```` ```bash ````.
- [ ] `generar`: `subprocess.run(["claude","-p","--model",modelo], input=prompt, capture_output=True, text=True, timeout=600)`.
- [ ] `td gen [sesion]`: sesión vacía → aviso; error IA → guarda `pasos.md` y avisa; si no, escribe en `TD_SALIDA` y copia en la sesión. Commit.

### Task 5: README + documento real

- [ ] README (qué es, instalación `pipx install .`, uso, privacidad/secretos, limitaciones).
- [ ] Adrián graba una sesión real; revisar documento generado; ajustar prompt si hace falta. Commit.
