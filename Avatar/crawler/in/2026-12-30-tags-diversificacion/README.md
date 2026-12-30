# Diversificación estructurada de tags · v1.3 propuesta

**Objetivo:** afinar el generador de RAG y la integración al core (fox.ask-jeeves.pro / fox.malapinta.es) sin alterar el registro existente ni el Atlas fijado.

## Grupos propuestos

| Grupo | Tags | Uso |
|-------|------|-----|
| Disciplinas | datos, sistemas, monitorizacion, riesgos | Base formativa existente |
| Tipo de fuente | cert, directorio, vendor, proyecto-libre, hardware, formacion | Clasificación del origen |
| Canal | rss, api, csaf | Evidencia de acceso automatizado |
| Estado documental | observado, hipotesis, laguna | Distinción para el generador de RAG |
| Derechos | derechos, procedencia | Filtro de integración al core |
| Tecnología | linux, bases-de-datos, oracle, mongodb, kernel, debian, redhat, silicio, firmware, x86, arm, gpu | Especificidad aditiva |

## Beneficios para el generador de RAG

- El generador puede seleccionar plantillas según `estado documental` (hipótesis vs. observado) sin inventar evidencia.
- Los tags de `derechos` y `procedencia` permiten excluir material no autorizado de la indexación.
- Los tags de tecnología específica mejoran la precisión de cruces transversales sin romper la taxonomía de disciplinas.

## Beneficios para la integración al core

- Filtrado por grupo antes de proponer una ficha.
- Compatibilidad con el esquema actual (kindDefaults + sourceAdditions).
- No requiere regenerar el Atlas 144+144.

## Uso

Archivo: `tags-diversificacion-v1.3-propuesta.json`

Se puede fusionar de forma aditiva sobre el `tags.json` existente. Las fuentes nuevas (Oracle, MongoDB) ya tienen entradas de ejemplo en `sourceAdditions`.

**No modifica el registro de fuentes ni activa ningún origen.**
