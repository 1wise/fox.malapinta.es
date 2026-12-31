# Incidencias y dictamen

## Piloto AMD · 2 pendientes de revisión humana

La [entrega de Avatar](https://github.com/1wise/fox.malapinta.es/tree/a2c298028b7170f9217d6c68ae2810ed2f19b76d/Avatar/out/2026-12-31-autocompletado-v1.6/validation-amd-security) contiene dos líneas de propuesta. Ambas cumplen el esquema editorial v1, incluidas las claves exactas y el estado `pending_human_review`. Se verificaron el triple de identidad, la URL, el idioma, la fecha publicada, los identificadores y los campos de la puntuación secundaria. Los resultados individuales y las referencias originales están en [revision-amd.jsonl](revision-amd.jsonl).

| Referencia | Campo contrastado | Dictamen |
| --- | --- | --- |
| CVE-2026-0479 | CWE-212, CVSS 4.0 secundaria 4,8, estado Received, 31/12/2026, inglés | Coherente. Pendiente |
| CVE-2025-62622 | CWE-125, CVSS 4.0 secundaria 4,8, estado Received, 31/12/2026, inglés | Coherente. Pendiente |

Cada fila abre las mismas nueve rutas. En ambas, la lista de productos está vacía. La mención de hardware y silicio se sostiene como descripción de etiquetas de origen. Una lectura sobre un componente concreto requiere evidencia adicional. Las preguntas son orientaciones editoriales y no acreditan un incidente, una práctica ni un resultado de juego.

## Qué queda por resolver

| ID | Hallazgo | Condición de cierre propuesta |
| --- | --- | --- |
| A1 | La lista de Avatar cubre el JSONL. Deja fuera README y manifest.json. | Entregar una revisión versionada con lista completa de salidas y huellas de entrada. Conservar el piloto. |
| A2 | El manifiesto indica la versión y la configuración, pero faltan la huella de derivación y el fichero de evidencia. | Adjuntar referencias por campo y huellas canónicas separadas. Marcar como laguna cualquier dato que falte. |
| A3 | La entrega se declara reproducible. Solo se observa una salida de autor. | Repetir la generación del mismo lote y cotejar las salidas canónicas. La repetición de esta auditoría verifica el control de calidad. |
| A4 | `generatedAt` declara 23:20:00 UTC. El [commit de Avatar](https://github.com/1wise/fox.malapinta.es/commit/a2c298028b7170f9217d6c68ae2810ed2f19b76d) registra 22:20:33 UTC del mismo día. La diferencia es de 59 min 27 s. | Aclarar el origen y la zona horaria en la siguiente entrega. Preservar ambas marcas. No corregirlas por inferencia. |
| E1 | Sin entrega verificable de Ei en la rama prevista ni en la salida de main del corte de revisión. | Fijar el commit real al recibirlo. Contrastar las asociaciones con Avatar y con el intérprete. No hay base para medir desacuerdos. |
| F1 | Ninguna fila exportada del Observatorio aporta evidencia de campo utilizable. | Contrastar cada motivo con un campo autorizado. Mantener pendientes las rutas sin respaldo. |
| F2 | 180 filas sin enriquecimiento permanecen fuera del delta. | Abrir la revisión desde [pendientes.csv](pendientes.csv) y conservar `needs_source` si faltan hechos verificables. |
| F3 | Las 32 filas en ruso no caben en el enumerado es/ca/fr/en. | Mantener `ru` y someter a revisión una ampliación de esquema. |
| H1 | El Archivo usa una identidad nativa diferente de `recordId`. | Acordar una correspondencia versionada antes de unir propuestas históricas. Conservar siempre la clave nativa y la huella de fila. |

## Coincidencias entre fuentes

Las seis URL repetidas del Observatorio corresponden a dos pares AMD–NVD, tres Red Hat–NVD y uno MongoDB–NVD. Coinciden los hechos, las referencias CVE, el idioma y la fecha de publicación. Cambian el editor, las etiquetas, el aviso de licencia, la referencia de derechos y la huella de metadatos. El apartado `observatorio.sharedReferences` de [resultados.json](resultados.json) identifica los pares y los campos discordantes. Una referencia común permite comparar ambas procedencias. La fusión automática perdería información.

Las 2.576 coincidencias de URL con el Archivo se cuentan por URL exacta. Se mantienen separadas por corpus. Las propuestas pendientes, duplicados de URL y ausencias de entrega no se contabilizan como rechazos factuales.
