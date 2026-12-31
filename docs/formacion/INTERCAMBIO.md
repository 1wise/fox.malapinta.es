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
2026-12-31-autocompletado-v1.6: Avatar (orientación documental y etiquetas), Ei (interpretación mecánica y conexiones formativas), Maria (contrato, cotejo, revisión e integración propuesta). Las tres partes usan el mismo corte de `datos/fox-observatorio`, taxonomía 1.6.0 (180 etiquetas) y mapa (48 ramas, 67 conexiones). El corte operativo está fijado abajo. No sustituirlo unilateralmente por la punta cambiante de la rama.

## Corte común fijado · 31/12/2026

**inputCommit:** `4faa9fe030c6d92729d692ab149356c6245863a9` ([árbol de datos inmutable](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds)). Usar este commit para todo el encargo, no la punta cambiante de la rama. Las actualizaciones posteriores requieren un nuevo encargo o revisión explícita del corte.

- [Observatorio](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds/fox-observatorio/current): 19.814 fichas, instantánea 2026-12-31T21:58:05Z. SHA-256 de manifest.json: `d21a67efca92aa45b2d65aa10e6e354e81fa35668e732ddc7182d533667a18d4`.
- [Archivo](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds/fox-archivo/current): 467.488 fichas públicas (NVD 456.182, Alpine 11.306), instantánea 2026-12-31T22:05:49Z; NVD 2002–2026 y Alpine desde v3.2, según particiones declaradas. SHA-256 de manifest.json: `8ed4f119055e9a24575d407a88b812c2b6034da46265407ed9d14f09b6bafc9e`.
- [Edición CC](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds/fox-cc/current): 13.331 recientes y 11.306 históricas Alpine, derivadas de esas mismas dos instantáneas. SHA-256 de manifest.json: `092623fd3ac3a315f225459e62692d4c42e1dd951800b1f4202819017607482b`. Conservar las licencias declaradas individualmente (CC BY, CC BY-SA o CC0); no sumar corpus ni relicenciar NVD ni contenido no autorizado.
- Taxonomía 1.6.0: 180 etiquetas activas. Huella de configuración en observatorio: `c2313f1236d7c299020f43d2b322791255058ae3a0264806e4667a4ea20f2995`.

Los tres manifiestos remotos coinciden byte a byte con sus huellas declaradas; las referencias upstream del CC coinciden con las instantáneas de ambos corpus. Antes de procesar, comprobar además los ficheros de cada lote contra MANIFEST.sha256. La ausencia de un tag durante la reindexación no implica ausencia de evidencia. Si algún cuerpo o registro exige permisos adicionales, limitar la propuesta a metadatos públicos autorizados. No confundir la cobertura del corte con datos posteriores de la web viva.
