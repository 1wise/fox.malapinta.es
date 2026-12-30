# FOX NOC 0.2.18 — rendimiento de publicación
30/12/2026. Requiere 0.2.17; conserva configuración, SQLite, permisos y todos los registros. El observatorio llegó a 14.136 referencias (10.592 openEuler); se observaron 504 intermitentes en ambas webs durante regeneración.

- Clasificación determinista previa a la publicación atómica; consultas reutilizan etiquetas y huella de configuración.
- Índice por palabras completas en lugar de recorrer todas las expresiones regulares por campo; conserva prioridad anterior de alias. Compatibilidad con instantáneas antiguas; una sola carga concurrente del fichero por proceso.
- Filtrado de catálogo sin construir texto de búsqueda cuando no se busca por texto; exclusiones siguen verificándose en cada petición. No se modifica límite por proveedor ni capacidad de registros.
- Pruebas de equivalencia de alias, etiquetas precalculadas, catálogo sintético de 15.000 fichas y suite histórica (114 pruebas).
- Instalación: sudo bash apply.sh; detiene el temporizador sólo hasta publicar y validar, sin interrumpir un ciclo activo. Reactiva su estado anterior. Copia y reversión ante fallo.
