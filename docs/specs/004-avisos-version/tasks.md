# Tasks — 004-avisos-version

- **Especificación:** [spec.md](./spec.md)
- **Plan técnico:** [plan.md](./plan.md)
- **Constitución:** [constitution.md](../../constitution.md)
- **Orden:** ejecutar en el orden indicado; cada tarea incluye sus pruebas.
- **Criterio global:** `python -m pytest -q` debe quedar en verde al cerrar cada tarea.
- **Estado de verificación:** implementado y verificado contra `correctest/`; `python -m pytest -q`: 194 passed (2026-12-17). Ejecutables reconstruidos con versión 0.1.0; `dist\CorrecTest.exe --autoprueba`: ok (hojas_leidas=1, corregidas=1).

## Fase 1 — Núcleo y textos

- [x] **T001 — Añadir la URL de versiones publicadas y los textos al catálogo**
  - **RF:** RF-1, RF-3, RNF-1, RNF-3, RNF-4
  - **Depende de:** —
  - **Hecho cuando:** `support.RELEASES_URL` es exactamente `https://github.com/rubolver/CorrecTest/releases`, `support.py` sigue importándose sin tkinter ni red, y la clave «Ver versiones publicadas en GitHub» existe con traducción no vacía en euskera e inglés; las claves del aviso de fallo y «Copiar enlace» ya existían y se conservan.

- [x] **T002 — Mostrar la acción al final de «Novedades» y el bloque de fallback oculto**
  - **RF:** RF-1, RF-2, RF-3
  - **Depende de:** T001
  - **Hecho cuando:** la pestaña muestra el botón «Ver versiones publicadas en GitHub» dentro del bloque «Novedades», justo después de «Próximamente» y antes de «Informar de un problema»; el bloque de fallback (aviso, campo de solo lectura con la dirección y botón «Copiar enlace») existe pero no está visible al abrir la pestaña; el orden y contenido del resto de bloques no cambia.

- [x] **T003 — Implementar la apertura, el fallback y la copia**
  - **RF:** RF-1, RF-2, RNF-1, RNF-2
  - **Depende de:** T002
  - **Hecho cuando:** pulsar la acción llama a `webbrowser.open` con la URL exacta y `new=2`; si devuelve falso, devuelve falso el doble o lanza una excepción, se muestra el aviso traducido y el bloque de fallback con la dirección seleccionable y el botón «Copiar enlace»; tras un fallo, un éxito posterior oculta aviso y dirección; «Copiar enlace» copia la URL exacta; no se realiza ninguna otra petición ni escritura.

## Fase 2 — Pruebas de aceptación

- [x] **T004 — Cubrir el núcleo y el catálogo en las pruebas unitarias**
  - **RF:** RF-1, RF-3, RNF-1, RNF-3, RNF-4
  - **Depende de:** T001
  - **Hecho cuando:** `tests/test_support.py` comprueba la dirección exacta (HTTPS, sin parámetros de rastreo), la clave nueva en los tres idiomas y la importación sin tkinter ni red; pasan PA-4 y PA-5.

- [x] **T005 — Cubrir la interfaz, el fallback y la ausencia de red en las pruebas de GUI**
  - **RF:** RF-1, RF-2, RF-3, RNF-1, RNF-2, RNF-5
  - **Depende de:** T003, T004
  - **Hecho cuando:** `tests/test_gui_help.py` comprueba PA-1 (apertura exacta solo al pulsar), PA-2 (fallback solo tras fallo, visible y copiable, oculto tras éxito posterior), PA-3 (sin peticiones HTTP propias ni escritura), PA-4 (traducción en tres idiomas) y PA-6 (no regresión de la pestaña); las pruebas de Tk se omiten explícitamente si Tk no está disponible.

## Fase 3 — Verificación, documentación y empaquetado

- [x] **T006 — Verificar la suite completa, actualizar documentación y reconstruir ejecutables**
  - **RF:** RF-1, RF-2, RF-3, RNF-1 a RNF-5
  - **Depende de:** T004, T005
  - **Hecho cuando:** `python -m pytest -q` pasa entero; se actualizan README, `docs/politica-versiones.md`, `CHANGELOG.md`, el estado de `spec.md` y la nota de verificación de este archivo; `.\construir_ejecutables.ps1` genera `dist\CorrecTest.exe` y `dist\CorrecTest_Instalador.exe` y la autoprueba del portable pasa.
