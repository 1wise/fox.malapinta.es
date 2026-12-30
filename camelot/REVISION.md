# G1.12 · Mesa editorial local (Camelot)
La ruta /revision/ se incluye exclusivamente en el build nativo. El menú Más la enlaza. No cambia las cuentas ni las API de producción, ni la portada o los veinte primeros registros de ambas colecciones.
- Importa los JSON de alertas y mantenimiento de Avatar, uno o ambos. Se conservan en el almacenamiento local del navegador; no se envían al servidor.
- Busca por código o título, filtra por colección, rama y estado. Las familias agrupan títulos normalizados; las copias exactas ignoran exclusivamente el código. Marcar duplicados no elimina registros.
- Guarda notas y revisiones locales. Un cambio en el registro de origen obliga a revisar de nuevo. Exporta el cuaderno íntegro para trasladarlo a otro navegador.
- Distingue una ficha documentada de un ejercicio simulado. La fase de detección de Avatar no exige referencias por cada propuesta; el cotejo de fuente y licencia CC BY 4.0 corresponde a la revisión editorial. La casilla es una declaración humana, no verificación automática de derechos.
- Exporta solo los candidatos listos para segunda revisión. El export no los publica ni convierte el catálogo de tendencias en una colección de hechos contrastados.
- No importar datos personales ni secretos. Exportar el cuaderno antes de borrar el almacenamiento.
## Pruebas
`python3 camelot/build-native.py` y `node --test camelot/test-review.mjs`.

## G1.13 · catálogo conceptual aprobado de Avatar
El atlas público /catalogo-top144/ conserva los 288 códigos originales y distingue las 24 familias de alertas y 22 de mantenimiento. Se publica como vocabulario de selección, no como una relación de 288 incidentes acreditados. Los dos JSON normalizados no contienen las cifras de mantenimiento, sucesión o bus factor sin fuentes; no se atribuye licencia ni procedencia externa no comprobada. La revisión individual y la biblioteca ya publicada quedan independientes.

## G1.14 · Top144 en las colecciones habituales
El tablón, Alertas y Mantenimiento presentan directamente 144 posiciones por colección en la edición nativa. La búsqueda por rama y código, selección, navegación y lectura conservan las familias de Avatar. El botón «Ver las 20 fichas anteriores» mantiene la colección Top20 y su progreso independiente. Los scripts y CSS del build nativo llevan un identificador de versión para evitar servir una navegación antigua desde caché. Prueba: `node --test camelot/test-top144-collections.mjs`.
