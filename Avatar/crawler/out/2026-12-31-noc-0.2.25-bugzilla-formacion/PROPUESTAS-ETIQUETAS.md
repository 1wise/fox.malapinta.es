# FOX · propuesta de taxonomía 1.4
Revisión de las 140 etiquetas de 1.3. **Propuesta para revisión, no activa ni cambia índices vigentes.** Tres dimensiones independientes: disciplina y tema; relación/facto documental; procedencia, estado y derechos. Tendencias son una vista agregada, no una etiqueta atribuida a una ficha por mera coincidencia.

## Prioridad 1 · campos ya disponibles
| ID propuesto | Regla verificable |
|---|---|
| bugzilla | Identificador explícito BUGZILLA-REDHAT-… en Bodhi o ficha pública validada; nunca deducir de un número aislado. |
| referencias-cruzadas | Dos o más tipos distintos de identificadores reconocidos (no dos publicaciones del mismo CVE); relación explícita o marcar co-cita. |
| correccion-disponible | Versión corregida documentada, p. ej. SecDB fixedVersions/securityFixes con CVE y versión. No inferir por severidad ni estado FIXED del ticket. |
| cvss-v2, cvss-v3, cvss-v4 | Versión publicada, no recálculo; 3.0 y 3.1 son subfiltros en el grafo. NVIDIA CSV sin versión no se clasifica aquí. |
| kev-confirmado | Identificador coincidente exactamente con CISA KEV, no con texto 'exploitation' ni con el nombre del editor. |
| estado-rechazado, estado-en-analisis | Solo valor explícito del campo NVD vulnStatus; no inferir de silencio. |

Conservar los 140 IDs, incluido **PostQuantum**; PQC, post-quantum y postcuántico son alias, no otra etiqueta. HNDL es concepto, no incidente demostrado.

## Prioridad 2 · ampliación temática, no afirmación de estado
- Datos: interoperabilidad, portabilidad, gestion-cambios, soberania-datos, accesibilidad-digital. No confundir accesibilidad con control de acceso. Inventario de componentes/SBOM como alias específico a inventario + supply-chain.
- Sistemas: automatizacion, identidades-maquina, aislamiento, endurecimiento, gestion-secretos, seguridad-memoria. Mantener embedded, edge-ai, firmware, virtualización, fabricantes y etiquetas de distribución; no duplicar.
- Monitorización: telemetria, respuesta-incidentes, forense. Telemetría implica contexto de observabilidad, no una medición del servicio.
- Riesgos: seguridad-ia (distinta de IA responsable), migracion-pqc, inventario-criptografico; ml-kem, ml-dsa, slh-dsa solo coincidencia de nombre estándar completo. Exposicion-documentada exclusivamente por rango explícito de versiones/producto, jamás exposición local.

Aliases candidatos en es/en/fr/ca, todos por palabras/frases completas y con evidencia por campo. Evitar Intel a partir de “intelligence”, ARM en “alarm”, uso genérico de “intelligence” o editor como prueba de producto afectado. Revisar el caso CERT-EU DDoS Guide etiquetado Intel/silicio antes de aceptar cambios. Separar **origen/editor** de **producto citado**; metadatos de fabricante no confirman impacto. 

## Prioridad 3 · requieren canal o campos comprobados
EPSS (valor y fecha numéricos, distinto de CVSS); VEX, CPE, purl, CNA, PSIRT como estructuras explícitas; ciclo-vida-soporte y fin-soporte solo fechas/estados oficiales; derechos-adaptacion y derechos-redistribucion solo condiciones específicas confirmadas. No activar por palabras sueltas ni asumir licencia de toda una fuente. Privado/registrado/local-only o CC solo a partir de política por registro; mantener Debian masivo fuera de la edición pública hasta autorización. No atribuir CC a la caché Bugzilla.

## Tendencias y visualización
Por periodo y editor/corpus, recuentos/denominador; si se calcula CVE distintos, distinguirlo de referencias publicadas. Series por CWE, CVSS versión/rol, distribución/paquete, fabricante y tickets. Reincidencia, crecimiento y concentración son hipótesis que precisan rango temporal, cobertura y baseline; mostrarlas como estadísticas, no tags léxicas. No sumar archivo y observatorio como incidentes únicos.

## Entrada a producción propuesta
Versionar reglas aparte; cotejar muestra estratificada de cada fuente (guías, EFF/UN, fabricantes y Linux), falsos positivos/negativos, evidencia por campo; comparar recuentos con 1.3 y medir coste sobre NVD/Alpine. Reconstruir índices derivados incrementalmente en /srv sin cambiar filas fuente, sin reiniciar crawler y sin acelerar consultas. Publicar nuevas reglas solo tras pruebas.
