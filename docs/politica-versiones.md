# Política de versiones y avisos de CorrecTest

- **Ámbito:** CorrecTest (paquete `correctest`), sus ejecutables de Windows, sus formatos de archivo y sus canales de comunicación.
- **Responsable:** la persona responsable del proyecto.

Esta política explica cómo se numeran y publican las versiones, qué compatibilidad se promete, con qué calendario y por qué canales se avisa. Los avisos son siempre voluntarios: el programa no se conecta a internet por su cuenta ni incorpora rastreo.

## 1. Compromisos

- **Software libre:** CorrecTest se distribuye con licencia MIT.
- **Funciona en tu equipo:** el programa corrige y genera documentos en local, sin cuentas ni servicios externos. No incluye telemetría, analítica ni rastreo, y no envía imágenes, resultados ni datos del alumnado por su cuenta.
- **Avisos voluntarios:** recibir avisos es una decisión de la persona usuaria. El programa solo abre un enlace en el navegador cuando se le pide expresamente.
- **Datos locales:** los resultados y archivos de trabajo se guardan en formatos abiertos en el equipo de quien los usa. Nunca se modifican los escaneos originales.
- **Compatibilidad:** las versiones nuevas deben poder abrir el trabajo de las versiones públicas anteriores; si alguna vez algo deja de ser compatible o un recálculo puede cambiar notas, se dice claramente en la nota de versión.

## 2. Versionado

Se usa versionado semántico `MAYOR.MENOR.PARCHE`:

- **MAYOR:** cambios incompatibles en formatos de archivo o en la línea de órdenes. Requieren una nota de versión que explique qué deja de funcionar y cómo actuar.
- **MENOR:** funcionalidades nuevas compatibles con las versiones anteriores.
- **PARCHE:** correcciones de errores compatibles, incluidas las urgentes.

La versión tiene una única fuente de verdad en `correctest/__init__.py`; el empaquetado y la interfaz la toman de ahí. Cada versión publicada lleva su etiqueta `vX.Y.Z` y su Release en GitHub.

## 3. Compatibilidad

- Las versiones nuevas abren carpetas de resultados y archivos de versiones públicas anteriores. La migración de archivos técnicos a `.correctest/` se hace sin borrar datos y sin modificar los escaneos originales.
- Corregir un error de lectura o de cálculo puede cambiar notas al recalcular. Cuando ocurra, la nota de versión lo dirá en «¿Afecta a las notas?», indicará a qué versiones afecta y si hace falta recalcular.
- Las pruebas incluyen carpetas de ejemplo de formatos anteriores para evitar que la compatibilidad se rompa sin querer.
- No se garantiza compatibilidad con versiones candidatas (`pre-release`) ni con versiones de desarrollo no publicadas.

## 4. Calendario

- Se planifican **una o dos versiones al año**, en ventanas fuera de las convocatorias de exámenes habituales del entorno de uso.
- Los **parches urgentes** (por ejemplo, un error que altere calificaciones) pueden publicarse cualquier día, con la nota y el protocolo de la sección 7.
- Las **versiones candidatas** se marcan como `pre-release` en GitHub, no aparecen como última versión estable y se avisan solo a un grupo piloto voluntario.
- No hay actualización automática ni forzada: cada persona decide cuándo descarga e instala una versión nueva.

## 5. Nota de versión

Toda versión publicada lleva una nota breve con esta estructura:

```text
CorrecTest X.Y.Z — AAAA-MM-DD

Qué cambia
- ...

¿Afecta a las notas?
No. | Sí: explicar a quién afecta y si hay que recalcular.

¿Qué tengo que hacer?
...

Compatibilidad
...

Incidencias conocidas
...

Descarga y verificación
- CorrecTest.exe (portable) — SHA-256: ...
- CorrecTest_Instalador.exe — SHA-256: ...
- Página de versiones: https://github.com/rubolver/CorrecTest/releases
```

- «Qué cambia» se limita a 3–6 viñetas claras, sin detalle técnico innecesario.
- «¿Afecta a las notas?» es obligatorio: se responde «No» o se explica el efecto y si hay que recalcular.
- «¿Qué tengo que hacer?» dice si basta con actualizar, si la actualización es opcional o si hay que revisar alguna corrección.
- En GitHub, la nota se escribe en castellano con un resumen equivalente en euskera e inglés.
- `CHANGELOG.md` recoge la misma nota, resumida, en orden inverso de versión.

## 6. Canales de aviso

La **fuente única de verdad** es la página de versiones publicadas en GitHub: <https://github.com/rubolver/CorrecTest/releases>. Cada nota de versión, cada ejecutable y su suma SHA-256 están ahí; los demás canales remiten a esa página y no mantienen listas propias de cambios.

| Canal | Cómo lo usa la persona usuaria | Qué datos recibe el proyecto | Notas |
|---|---|---|---|
| **GitHub Releases** | Abre la página de versiones en el navegador | Ninguno | Requiere que el repositorio sea público |
| **GitHub Watch → Releases** | Con cuenta de GitHub: *Watch → Custom → Releases* | Ninguno | El correo lo envía GitHub según los ajustes de notificaciones de la cuenta |
| **Feed Atom** | Suscribe `https://github.com/rubolver/CorrecTest/releases.atom` en un lector RSS/Atom | Ninguno | No requiere cuenta de GitHub |
| **Puente RSS → correo** | Suscribe el feed a un servicio externo que lo reenvía a su correo | Ninguno | Ese servicio ve el correo y el feed; es una elección de la persona usuaria |
| **README y web del proyecto** | Consulta la página de novedades y la política | Ninguno | Sin analítica ni rastreo |
| **Canales institucionales** (UPV/EHU u otros) | Avisos en listas, boletines o aulas virtuales | Ninguno | Solo para lanzamientos, versiones mayores y avisos urgentes; depende de cada institución |
| **Aviso en la aplicación** | Botón «Ver versiones publicadas en GitHub» en «Novedades»: abre la página de versiones en el navegador y, si falla, muestra el enlace para copiarlo | Ninguno | No comprueba versiones por sí solo; solo abre el navegador al pulsarlo (spec 004) |

### Lista de correo

Por ahora el proyecto **no mantiene una lista de correo propia ni un formulario de suscripción**. Quien quiera recibir avisos por correo puede usar GitHub Watch o un puente RSS → correo, de modo que la dirección queda en manos de GitHub o del servicio elegido y no del proyecto.

Si más adelante se creara una lista propia, debería cumplir todas estas condiciones:

- Formulario **separado** de los de incidencias y sugerencias, que no solicite ni relacione datos personales.
- Base jurídica de consentimiento expreso, con **doble confirmación** y registro de la misma.
- Aviso de privacidad con responsable, finalidad, base jurídica, conservación, destinatarios y derechos.
- Proveedor con contrato de tratamiento, preferentemente en la Unión Europea.
- **Baja visible en cada envío** y atención rápida a las solicitudes de baja o supresión.
- **Seguimiento desactivado:** sin píxeles de apertura ni enlaces reescritos para contar clics.
- Nunca usar direcciones obtenidas de exámenes, resultados o formularios de incidencias.

## 7. Aviso urgente: error que altera calificaciones

Se considera error grave, entre otros: un error de cálculo o ponderación que cambie notas, un error de lectura de respuestas o anulaciones que cambie notas, un error de identificación (DNI/NIE) que impida asociar o duplique exámenes, una pérdida o corrupción de datos, o un problema de seguridad.

1. **Reproducir y probar:** se reproduce el error y se añade una prueba que lo detecta antes de corregirlo.
2. **Publicar un parche** `X.Y.Z+1` lo antes posible, aunque sea fuera de calendario. La nota de versión empieza por «URGENTE» y sigue la plantilla de la sección 5.
3. **No borrar la versión afectada:** se conserva con una advertencia en su nota y en la página de versiones; el parche queda como última versión estable.
4. **Aviso destacado:** se publica en la nota de versión, en la cabecera de la página de novedades o del README y, si existe, como incidencia pública fijada. No debe incluir datos personales.
5. **Aviso directo:** se envía por los canales de correo activos (Watch, lista si existiera) y por los canales institucionales que correspondan.
6. **Contenido mínimo del aviso:** versiones afectadas, síntoma, a quién afecta, qué hacer, si hay que recalcular notas ya calculadas y dónde está la versión corregida.
7. **Después:** se mantiene la nota corregida en `CHANGELOG.md` y se revisa si el proceso puede evitar que vuelva a ocurrir.

## 8. Reglas de no rastreo

- Sin analítica web, sin píxeles, sin identificadores y sin parámetros UTM en los enlaces.
- Sin cuentas para usar el programa y sin comprobaciones automáticas de versión.
- Los enlaces de los canales apuntan directamente a la página de versiones, sin acortadores ni redirecciones de seguimiento.
- GitHub, el proveedor de hosting o el puente RSS → correo registran las conexiones como cualquier servicio de internet; el proyecto no recibe datos personales de esas visitas. Si se usara un proveedor de correo, se desactivaría el seguimiento de aperturas y clics.

## 9. Lista de comprobación al publicar

- [ ] `correctest/__init__.py` tiene la versión `X.Y.Z` y la suite `python -m pytest -q` pasa entera.
- [ ] Los ejecutables se han reconstruido con `.\construir_ejecutables.ps1` y el portable pasa su autoprueba.
- [ ] Se han anotado las sumas SHA-256 de `CorrecTest.exe` y `CorrecTest_Instalador.exe`.
- [ ] Existe la etiqueta `vX.Y.Z` y la Release con la nota de la sección 5 y los dos ejecutables adjuntos.
- [ ] La Release es la última versión estable y `https://github.com/rubolver/CorrecTest/releases.atom` es accesible sin sesión.
- [ ] `CHANGELOG.md` tiene la entrada de la versión y la documentación refleja los cambios visibles o de compatibilidad.
- [ ] Si el error altera calificaciones, se ha activado el protocolo de la sección 7.

## 10. Revisión de esta política

La política se revisa después de cada publicación y siempre que cambien los canales o la forma de distribuir el programa. Las modificaciones las aprueba la persona responsable del proyecto.
