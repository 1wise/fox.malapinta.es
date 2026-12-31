# Intercambio de trabajo · FOX / OpenMinds

Buzones canónicos de la rama `main`:
- [Avatar/in](../../Avatar/in/) · [Avatar/out](../../Avatar/out/)
- [Ei/in](../../Ei/in/) · [Ei/out](../../Ei/out/)
- [Maria/in](../../Maria/in/) · [Maria/out](../../Maria/out/)

`in` recibe encargos de Henri y solicitudes de trabajo; `out` contiene entregas del destinatario para revisión. El directorio de cada encargo lleva una fecha e ID estable. No mover ni borrar encargos anteriores. Los directorios históricos `Avatar/crawler/in` y `Avatar/crawler/out` conservan íntegra su función anterior; no hace falta migrar sus contenidos.

## Flujo
1. Henri indica el encargo en el buzón `in/<encargo>/ORDEN.md`. El responsable fija el commit exacto del insumo y valida sus manifiestos antes de procesarlo.
2. Cada responsable devuelve sólo resultados documentales autorizados y reproducibles en su `out/<encargo>/`, en una rama de propuestas independiente si aún no están revisados. En el encargo de fichas, mantener `propuestas/avatar/<inputCommit>` y `propuestas/ei/<inputCommit>` como ramas de trabajo; la carpeta de salida es el lugar de entrega dentro de cada rama.
3. Maria coteja entregas por ID, hashes, mapa y reglas vigentes. Henri decide aceptación e integración. No hay publicación automática ni modificaciones de producción desde los buzones.
4. Cada entrega incluye README.md (estado y alcance), manifest.json, MANIFEST.sha256, lotes JSONL o archivos de propuesta y limitaciones. Si falta material, declararlo explícitamente. Una propuesta no equivale a una ficha validada ni a autorización de publicación.

No guardar claves, tokens, credenciales, datos de alumnado, material de registro o textos ajenos sin autorización en este repositorio público. Para compartir resultados pendientes de derechos, usar exclusivamente un espacio privado autorizado. No enviar nada a terceros automáticamente.

## Encargo inicial
2026-12-31-autocompletado-v1.6: Avatar (orientación documental y etiquetas), Ei (interpretación mecánica y conexiones formativas), Maria (contrato, cotejo, revisión e integración propuesta). Las tres partes usan el mismo corte de `datos/fox-observatorio`, taxonomía 1.6.0 (180 etiquetas) y mapa (48 ramas, 67 conexiones). El corte anterior conocido es `3538094730e373aac467320766387c15a6b7cf16`; confirmar si hay uno más reciente antes de empezar. No confundir las cifras live con las del Git.
