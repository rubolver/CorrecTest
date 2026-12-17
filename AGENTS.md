# AGENTS.md — CorrecTest

## Proyecto

CorrecTest (paquete `correctest`) corrige exámenes tipo test en papel a partir de escaneos o fotos y genera hojas de respuestas PDF listas para imprimir. Funciona en local, sin IA ni servicios externos. Su lema de marca es «Automated Multiple-Choice Exam Correction for Higher Education», que se muestra siempre en inglés en la interfaz.

Núcleo en Python 3.11+ en `correctest/`, con tres vías de uso: CLI (`correctest` / `python -m correctest`), app de escritorio tkinter (`correctest-gui` / `python -m correctest.gui`) y empaquetado con PyInstaller e Inno Setup. Los textos de interfaz están en castellano, euskera e inglés.

Esta carpeta `CorrecTest/` es el proyecto completo y autónomo (y la raíz de su repositorio Git): contiene `correctest/` (incluidos los recursos en `correctest/recursos/`), `tests/`, `ejemplo/`, `instalador/CorrecTest.iss`, `construir_ejecutables.ps1`, `generar_version_info.py`, `correctest_app.py`, `pyproject.toml`, `README.md`, `LICENSE` y la documentación SDD en `docs/`. Todos los comandos y rutas de este archivo son relativos a `CorrecTest/`.

Nombre: usa `correctest` para todo identificador técnico (paquete, imports, orden de terminal, archivos y carpetas). «CorrecTest» solo aparece en textos para personas.

## Flujo de trabajo (SDD)

Cada tarea sigue este orden y no se salta pasos:

1. **Leer.** `docs/constitution.md` y la spec activa en `docs/specs/`. Si hay varias o ninguna es la activa, pregunta cuál.
2. **Comprobar el alcance.** Si la tarea pide algo que la spec no recoge o contradice, para y pregúntalo; no lo decidas tú. Propón el cambio de spec en tu respuesta, sin editar la spec.
3. **Implementar** solo lo que dice la spec, en cambios pequeños y revisables.
4. **Verificar** (ver «Definición de terminado»).
5. **Cerrar.** Marca en `tasks.md` lo hecho y anota lo pendiente. Si cambió el comportamiento, indica qué parte de la spec hay que actualizar.

## Comandos

- Ejecutar: `python -m correctest <comando>` (`generar`, `preparar`, `init`, `grade`, `recalcular`), `correctest` para la CLI, o `correctest-gui` / `python -m correctest.gui` para la aplicación de escritorio.
- Entorno: usa el `.venv` de esta carpeta si existe (Python 3.11+). Para instalar dependencias: `python -m pip install -e ".[dev]"`.
- Tests: `python -m pytest -q`.
- Construir ejecutables (Windows): `.\construir_ejecutables.ps1` desde `CorrecTest/`, con Python 3.11+, PyInstaller e Inno Setup 6 instalados. Genera `dist\CorrecTest.exe` (portable) y `dist\CorrecTest_Instalador.exe` (instalador) usando `instalador\CorrecTest.iss`.
- No hay linter ni formateador; no introduzcas uno sin acordarlo.

## Convenciones

- Dependencias solo en `pyproject.toml`. El núcleo no usa red ni servicios externos.
- Identificadores, docstrings y comentarios en inglés (por ejemplo `load_config`, `read_corrections`). Anotaciones de tipo opcionales.
- Todo literal visible para el usuario va por `correctest/i18n.py`, con sus tres idiomas (castellano, euskera e inglés). No se traduce el código, solo la interfaz. Excepción: el lema de marca fijo en inglés no se traduce.
- En los textos visibles para personas se dice «respuestas correctas», no «clave». Los identificadores internos, las claves de configuración (`clave`, `claves`), los estados guardados (`sin_clave`, `falta_clave`) y los nombres de opciones de la CLI no se renombran para no romper formatos existentes.
- Las plantillas admiten hasta 50 ítems (30 por defecto) y un logo propio PNG/JPG/JPEG opcional; el logo de la EHU es el valor por defecto.
- Las especificaciones y la documentación están en español; el código y los mensajes de commit, en inglés.
- Si cambias algo de lectura OMR, prueba con casos desfavorables (foto torcida, marca débil, doble marca), no solo con hojas limpias.

## Límites (pide permiso antes de tocarlos)

- **Datos del examen:** clave de respuestas, puntuación y ponderación.
- **Formatos externos:** `resumen.json`, códigos de salida de `grade`, Excel, `examen.toml`, y la estructura de `resultados/` y `.correctest/`. Cambiarlos exige actualizar antes la spec.
- **Nombres públicos:** paquete, orden de terminal y nombre de la app. Cambiarlos exige actualizar antes la spec.
- **Dependencias:** añadir o cambiar cualquiera, con la licencia que tenga: el proyecto es open source y no admite dependencias de pago.
- **Documentos de gobierno:** `docs/constitution.md`, `docs/specs/` y este `AGENTS.md`; solo por petición explícita.
- **Empaquetado:** `construir_ejecutables.ps1`, `instalador/CorrecTest.iss`, `correctest_app.py` y `correctest/recursos/`; no los cambies sin pedirlo.

## Datos personales

- Los resultados contienen datos personales: no los subas al repositorio ni los envíes fuera del equipo, tampoco imágenes, DNI o notas.
- Para pruebas usa solo datos ficticios.
- Nunca adivines marcas dudosas ni un DNI: se resuelven en `revision.html` (`.correctest/correcciones.csv`).

## Definición de terminado

- `python -m pytest -q` pasa entero; si no aplica, di por qué.
- Si el cambio afecta al empaquetado, `.\construir_ejecutables.ps1` genera correctamente `dist\CorrecTest.exe` y `dist\CorrecTest_Instalador.exe`.
- `tasks.md` está al día.
- Informas de qué has cambiado, qué has probado y qué queda sin comprobar.