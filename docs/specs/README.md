# Especificaciones de CorrecTest

Esta carpeta reúne las especificaciones de desarrollo de CorrecTest. Cada carpeta `NNN-slug/` es una unidad de desarrollo guiado por especificaciones (SDD) y corresponde a una funcionalidad o ámbito con alcance, plan técnico, tareas y verificación propios.

La numeración identifica cada especificación de forma estable. Las especificaciones se conservan separadas para mantener la trazabilidad entre lo especificado, lo planificado y lo verificado; no se fusionan ni se renumeran.

## Índice

| Especificación | Alcance | Estado | Relación |
|---|---|---|---|
| [001-generar-plantilla](001-generar-plantilla/spec.md) | Generación de plantillas PDF de hojas de respuestas: modelo, bloque, ítems, opciones, textos, logo e idiomas. | implementada | Base de la corrección de 002. |
| [002-corregir-lote](002-corregir-lote/spec.md) | Corrección de un lote de exámenes: lectura, incidencias, revisión, puntuación, ponderación, informes y recálculo. | implementada | Consume las plantillas generadas por 001. |
| [003-ayuda-comentarios](003-ayuda-comentarios/spec.md) | Pestaña «Ayuda y comentarios»: canales de incidencia y sugerencia, diagnóstico local y novedades. | implementada | Comparte la pestaña con 004. |
| [004-avisos-version](004-avisos-version/spec.md) | Acción para abrir en el navegador la página de versiones publicadas, con fallback copiable. | implementada | Forma parte de la pestaña de 003; no afecta a 001 ni a 002. |
| [005-identidad-institucional](005-identidad-institucional/spec.md) | Franja institucional de la EHU en la ventana principal y bloque de autoría e institución en «Acerca de». | implementada | Interfaz transversal a 001, 002 y 003; coherente con el logo por defecto de 001. |

## Contenido de cada especificación

- `spec.md`: el QUÉ y el POR QUÉ (usuarios, requisitos, casos límite, criterios de aceptación y fuera de alcance).
- `plan.md`: el CÓMO técnico (módulos, modelo de datos, contrato de interfaz, decisiones y estrategia de pruebas).
- `tasks.md`: la descomposición en tareas verificables y la nota de verificación.

## Orden de lectura recomendado

1. [Constitución de CorrecTest](../constitution.md): principios no negociables que gobiernan todas las especificaciones.
2. [001-generar-plantilla](001-generar-plantilla/spec.md).
3. [002-corregir-lote](002-corregir-lote/spec.md).
4. [003-ayuda-comentarios](003-ayuda-comentarios/spec.md).
5. [004-avisos-version](004-avisos-version/spec.md).
6. [005-identidad-institucional](005-identidad-institucional/spec.md).

## Licencia

La documentación de `docs/`, incluidas estas especificaciones, se publica bajo Creative Commons Atribución 4.0 Internacional (CC BY 4.0); consulta [LICENSE-DOCS](../../LICENSE-DOCS). El código se distribuye bajo MIT; consulta [LICENSE](../../LICENSE).
