# Fox Ask-Jeeves · Crawler v0.1 · Entrega Avatar

**Fecha:** 2026-12-28  
**Rama:** `edicion/fox-crawler-preliminar`  
**Carpeta de entrega:** `Avatar/crawler/in/2026-12-28-v0.1/`

## Propósito

Directorio preliminar de fuentes y módulo de normalización. Sin tráfico de red. Todas las fuentes permanecen deshabilitadas para producción.

## Arquitectura propuesta

```
Directorio XML → permiso → adaptador (RSS/API) → normalización → propuesta JSONL → revisión humana → exportación autorizada
```

- Python modular.
- XML como registro canónico de fuentes.
- JSONL como contrato de propuestas.
- SQLite opcional y regenerable (no fuente única).
- Sin modelos ni APIs externas en la ingesta inicial.
- Normalización de metadatos; el texto original se conserva sin alterar.

## Módulos

- `normalizar.py` — normalización y generación de manifiesto reproducible (sin red).
- `fuentes-propuestas.xml` — ampliación inicial + lagunas explícitas.
- `schema-propuesta.json` — esquema provisional de propuesta.
- `fixtures/` — ejemplos sintéticos.
- `tests/` — comprobaciones de determinismo y rechazo.

## Reproducción (sin red)

```bash
python3 normalizar.py --fuentes fuentes-propuestas.xml --out ./salida
```

## Criterios de aceptación

- Misma entrada → mismos bytes (salvo fecha explícita).
- Fuentes duplicadas, derechos ausentes o origen no autorizado → rechazo o cuarentena.
- Ninguna publicación automática.
- Ningún catálogo previo modificado.
- Campos desconocidos = null.

## Limitaciones

- Ampliación mínima. No es catálogo exhaustivo.
- No se ha contactado a organismos ni se ha realizado ningún rastreo.
- Pilotos (CERT-FR, Red Hat) solo documentados; activación pendiente de aprobación.
