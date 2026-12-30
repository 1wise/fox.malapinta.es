# FOX NOC 0.2.13 · NVD/NIST general

Requiere 0.2.12. Se añade NVD como editor con ficha propia, canal API público, enlace a su lista de novedades técnicas y filtro `source=nvd-cve` en ambas webs. Los cinco canales de fabricantes conservan sus criterios y el mismo proveedor compartido.

- [CVE API 2.0](https://nvd.nist.gov/developers/vulnerabilities), [recomendaciones NVD](https://nvd.nist.gov/developers/start-here), [condiciones](https://nvd.nist.gov/developers/terms-of-use).
- Consulta acotada de comprobación: HTTP 200, un registro solicitado y 2.435 coincidencias de modificación en las últimas 24 horas. Son CVE modificados, no necesariamente nuevos. Sin descargar todas las páginas en la comprobación.
- Ventanas UTC de modificación de 24 horas a partir de la primera ronda; cursor SQLite persistente, 100 registros por página, una página por turno del proveedor (660 s), avance sólo después de validar y guardar la respuesta. Sin importación masiva histórica. Si hay error o suspensión no se avanza el cursor ni se fuerza un reintento. La ventana se vuelve a abrir al día siguiente sin esperar 24h desde la última página; datos acumulados, actualización de una ficha por CVE. La paginación de una API cambiante no prueba cobertura histórica íntegra.
- Fichas FOX con identificador, publicación, modificación, estado y puntuaciones exactas con fuente emisora, cuando existen. No se publican descripciones, vectores ni enlaces arbitrarios. No se atribuyen nuestras fichas al NVD como documentación original; se distingue de los datos factuales recibidos y no se implica aval. Los registros rechazados conservan explícitamente ese estado.
- Alpine SecDB: se admite sintaxis de versiones del editor más amplia y filas individuales no interpretables no invalidan todas las demás; se informa de cobertura parcial y no se elimina el catálogo anterior si hay filas defectuosas. La causa exacta del primer HTTP 200 rechazado no ha sido confirmada; la próxima consulta ordinaria verificará el resultado. No se altera la pausa de seguridad o el próximo turno.
- Instalación verificable, sin cambiar secretos, firewall ni ritmo global; pruebas sin red y restauración de archivos/configuración si falla.

Los contadores NVD y Alpine distinguen fichas estructuradas de enriquecimiento API CERT-FR y lecturas documentales. No son nuevos incidentes detectados por FOX.
