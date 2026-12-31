# Maria · revisión de entrega Ei (31/12/2026)

**Estado: validación técnica del Observatorio, no aprobación editorial ni publicación de fichas.**

Entrada común: `4faa9fe030c6d92729d692ab149356c6245863a9`.
Paquete recibido de Henri: `ei-autocompletado-v1.6-4faa9fe.zip`, SHA-256 `688533fbe1c80bcac45e8b64d0f308a29bda3542f13864b17d0ea9b6e082b38c`. No se añade el ZIP ni los lotes a main.

## Comprobaciones independientes

- Integridad ZIP correcta, 35 entradas (34 archivos acreditados por MANIFEST.sha256). Manifiesto y pines de mapa, taxonomía e intérprete 1.6.0 cotejados contra el contrato activo.
- Las 26 fuentes, sus SHA-256 de entrada y salida, las 19.814 identidades/rowSha256 sin duplicados, URL y licencia de cada ficha coinciden con el corte remoto.
- 317 filas (AMD 2, Intel 315) reproducidas independientemente con compileMechanical del contrato aprobado; coincidencia profunda exacta de mechanicalResult y repetición determinista. No se ejecutaron scripts del ZIP.
- 48 ramas con candidatos, 119 etiquetas distintas presentes y 199.736 relaciones etiqueta-rama (no fichas ni candidatos únicos; una ficha puede generar varias relaciones). Todo sigue pending_human_review, requires_review, countsAsGameplayEvidence=false. No interpretar cobertura como relevancia probada.

## Bloqueos, no defectos imputables a Ei

1. El Observatorio 4faa9fe exporta tags pero no tagEvidence. Las 19.814 fichas carecen de esa evidencia. El intérprete distingue correctamente navegación de evidencia; los tags genéricos no acreditan hardware.
2. El archivo histórico de 467.488 fichas tiene sus identificadores originales y hashes, pero no la proyección recordId/tags/tagEvidence que requiere la interfaz mecánica. Ei lo dejó diferido, correctamente. La edición CC es un subconjunto, no se duplica.
3. Ejemplos de relaciones demasiado amplias: mantenimiento genérico con hw-baselines; hardware genérico con hw-acceso-fisico; gpu con memoria volátil. Son candidatos de contraste y no diagnósticos de falso positivo confirmado; exigir evidencia explícita para ascender una relación semántica. No activar reglas ni etiquetas candidatas sin revisión.

## Acción siguiente a cargo de Maria / FOX

Preparar una **proyección mecánica derivada** y versionada, separada de las filas factuales y del export ordinario, con identificador estable por dataset/source/ID original, rowSha256 fuente preservado, tags, tagEvidence verificable (sin cuerpos ni datos privados), taxonomía, huella de derivación y procedencia. Emplear la evidencia real producida por las reglas, no extrapolar de nombres de fabricantes; si la evidencia falta, mantener requires_review. El histórico debe cubrir NVD y Alpine con sus IDs originales y rangos, sin relicenciar ni exportar Debian privado. CC se construye como subconjunto conforme a licencias individuales. Generar y validar de forma progresiva en /srv, emitir manifest y hashes por shard; no modificar 4faa9fe ni los resultados Ei existentes. Un corte nuevo requiere pin explícito de entrada y revisión de Henri. Mientras tanto Ei puede conservar sus candidatos de navegación para contraste con Avatar; no es necesario volver a interpretar el mismo lote sin cambios.

La próxima revisión cruzada exige las propuestas de Avatar y sus evidencias sidecar. No hay fusión a producción ni modificación de las partidas.
