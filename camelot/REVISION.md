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
