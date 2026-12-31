# Revisión técnica de Maria · validación AMD

Entrada: `4faa9fe030c6d92729d692ab149356c6245863a9`. Entrega examinada: [a2c2980](https://github.com/1wise/fox.malapinta.es/tree/a2c298028b7170f9217d6c68ae2810ed2f19b76d/Avatar/out/2026-12-31-autocompletado-v1.6/validation-amd-security/).

**Resultado: 2/2 fichas coherentes con sus filas fuente.** Triple de identidad, URLs, CWE, CVSS secundaria 4.0, estados, publicación y lengua cotejados. SHA-256 de propuestas coincide con MANIFEST.sha256. Campos exactos compatibles con el esquema editorial v1. No se acredita una ejecución repetida sólo por observar una salida; no hay aprobación editorial automática.

Antes de escalar el lote, completar el piloto:
- JSONL separado de etiquetas y evidencia (no añadir propiedades al esquema editorial v1): triple de identidad, sourceId, tagId, campo y valor factual exacto permitido, razón, URL, estado y huella de tags/evidencia. Las etiquetas candidatas quedan separadas.
- Fijar SHA-256 de mechanical/derivation.json del contrato 1.6.0 y las huellas exigidas; manifest.json incluye cobertura, checkpoint y entradas/salidas por fichero. MANIFEST.sha256 cubre propuestas, sidecar, manifest y README, sin auto-hash recursivo del propio fichero. Reejecutar piloto y cotejar resultados canónicos (fechas de ejecución separadas).
- No confundir la fecha declarada por el proceso con una observación documental ni inventar campos. Para idiomas fuera de es/ca/fr/en, preservar lengua original; proponer ampliación explícita del esquema, no forzar códigos ni traducir sin derechos.

**Continuación:** fuentes pequeñas pendientes en paralelo (una cola por fuente), luego resto de incompletas, delta y archivo histórico por fuente/año, con checkpoints reanudables. CC es una proyección autorizada de los otros corpus, no una tercera cola de enriquecimiento duplicado. Si una ficha aparece en ambos, mantener procedencias y licencias, reutilizar resultados sólo si identidad y huellas lo permiten. Mantener las categorías formativas y límites del contrato, sin inventar impacto o casos reales. Ningún resultado pasa a producción sin revisión de Henri.

Estado: validación documental preliminar correcta; pendiente completar las garantías de reproducibilidad y revisión humana.
