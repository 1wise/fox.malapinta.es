# Maria · coordinación y control de calidad del autocompletado

## Corte común fijado · 31/12/2026

**inputCommit:** `4faa9fe030c6d92729d692ab149356c6245863a9` ([árbol de datos inmutable](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds)). Usar este commit para todo el encargo, no la punta cambiante de la rama. Las actualizaciones posteriores requieren un nuevo encargo o revisión explícita del corte.

- [Observatorio](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds/fox-observatorio/current): 19.814 fichas, instantánea 2026-12-31T21:58:05Z. SHA-256 de manifest.json: `d21a67efca92aa45b2d65aa10e6e354e81fa35668e732ddc7182d533667a18d4`.
- [Archivo](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds/fox-archivo/current): 467.488 fichas públicas (NVD 456.182, Alpine 11.306), instantánea 2026-12-31T22:05:49Z; NVD 2002–2026 y Alpine desde v3.2, según particiones declaradas. SHA-256 de manifest.json: `8ed4f119055e9a24575d407a88b812c2b6034da46265407ed9d14f09b6bafc9e`.
- [Edición CC](https://github.com/1wise/fox.malapinta.es/tree/4faa9fe030c6d92729d692ab149356c6245863a9/feeds/fox-cc/current): 13.331 recientes y 11.306 históricas Alpine, derivadas de esas mismas dos instantáneas. SHA-256 de manifest.json: `092623fd3ac3a315f225459e62692d4c42e1dd951800b1f4202819017607482b`. Conservar las licencias declaradas individualmente (CC BY, CC BY-SA o CC0); no sumar corpus ni relicenciar NVD ni contenido no autorizado.
- Taxonomía 1.6.0: 180 etiquetas activas. Huella de configuración en observatorio: `c2313f1236d7c299020f43d2b322791255058ae3a0264806e4667a4ea20f2995`.

Los tres manifiestos remotos coinciden byte a byte con sus huellas declaradas; las referencias upstream del CC coinciden con las instantáneas de ambos corpus. Antes de procesar, comprobar además los ficheros de cada lote contra MANIFEST.sha256. La ausencia de un tag durante la reindexación no implica ausencia de evidencia. Si algún cuerpo o registro exige permisos adicionales, limitar la propuesta a metadatos públicos autorizados. No confundir la cobertura del corte con datos posteriores de la web viva.

Usar el mismo corte de datos fijado abajo que Avatar y Ei. Verificar manifiestos y huellas reales antes de cotejar. No confundir la web viva con el Git publicado. La taxonomía activa es 1.6.0 (180 etiquetas, incluidas 40 de hardware; mapa de 48 ramas y 67 conexiones). Verificar el contrato de derivación fijado por los otros dos encargos.

- Revisar propuestas por inputCommit, recordId y rowSha256, además de las huellas de etiquetas, evidencias y derivación; preservar hechos, fuente, licencia, idioma y procedencia.
- Contrastar discrepancias, lagunas, duplicados, ambigüedad y cobertura por rama/fuente. No declarar una relación formativa sin evidencia. Separar hechos de orientación y pruebas ficticias. No promover automáticamente etiquetas candidatas.
- Generar un informe de aceptación/rechazo/pendiente y una propuesta de integración reproducible, sin alterar las fichas fuente. Preparar una edición CC separada sólo donde el uso esté efectivamente autorizado; no incluir publicaciones registradas, privadas ni cuerpos no autorizados.
- Verificar compatibilidad con el árbol y los generadores RAG, manteniendo la decisión editorial y docente de Henri. No modificar producción ni partidas. No incorporar resultados sin revisión de Henri.

Entregar en `Maria/out/2026-12-31-autocompletado-v1.6/`, rama de propuestas `propuestas/maria/<inputCommit>` si aún no hay autorización de integración. Adjuntar manifest.json, MANIFEST.sha256, informe de cobertura, incidencias, resultados de comprobación y propuesta de integración. No inventar entregas de Avatar o Ei.

Órdenes relacionadas: [Avatar](../../../Avatar/in/2026-12-31-autocompletado-v1.6/ORDEN.md), [Ei](../../../Ei/in/2026-12-31-autocompletado-v1.6/ORDEN.md), [protocolo](../../../docs/formacion/INTERCAMBIO.md).
