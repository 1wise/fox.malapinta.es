# Revisión del árbol formativo FOX · propuesta 31-12-2026
OpenMinds / 1wise · revisión editorial de las 24 subramas, **sin reescribir los 144 itinerarios de seis pasos ni los 288 casos Atlas**.

## Base comprobable
Corte documental Git [3538094730e373aac467320766387c15a6b7cf16](https://github.com/1wise/fox.malapinta.es/tree/3538094730e373aac467320766387c15a6b7cf16/feeds): observatorio 17.437 referencias, 31-12 02:51 UTC; archivo 355.958, 03:05 UTC (NVD 345.914 y Alpine 10.044). Son conjuntos diferentes, no sumar como incidentes únicos. La cobertura pública posterior de Camelot es mayor; esta revisión usa el corte Git inmóvil.

## Subramas: qué conservar y qué ampliar
| Disciplina/subrama (ID vigente) | Propuesta y entregable |
|---|---|
| Datos · integridad-copia | Conservar laboratorio de cotejo; manifiesto/hash y control de origen, distinguir integridad de disponibilidad. |
| Datos · respaldo-datos | Conservar práctica de restauración comprobada; evidencias antes/después, no inferirla de boletines. |
| Datos · esquemas-datos | Ampliar a compatibilidad/migración, versionado y dependencias de bases de datos. |
| Datos · registro-cambios | Trazabilidad documental; distinguir fecha publicada, modificación, observación y corte. |
| Datos · fuentes-contraste | Relacionar fuente, CVE, CWE, CVSS (versión/emisor/rol), alias Bugzilla y licencia; marcar incertidumbre. |
| Datos · capacidad-datos | Conservar actividad medible en laboratorio (capacidad, crecimiento, retención); corpus de guías pendiente. |
| Sistemas · redundancia-servicio | Relacionar redundancia y continuidad sin equiparar diseño con recuperación demostrada. |
| Sistemas · arranque-configuracion | Conservar prácticas iPXE/arranque, configuración controlada y rollback. |
| Sistemas · dependencia-nodo | Ampliar dependencias de paquetes, firmware, cadena de suministro e inventario explícito. |
| Sistemas · actualizacion-sistema | Comparar distribución, release, build, versión corregida, ticket y boletín; estado FIXED no prueba parche instalado. |
| Sistemas · control-acceso | Identidad/autenticación, privilegios mínimos, directorios, correo y TLS. |
| Sistemas · capacidad-sistema | Virtualización, edge/embedded y presupuestos de recursos; no inferir cargas locales. |
| Monitorización · metricas-umbral | Conservar medida y periodo de referencia, asociar observabilidad sin duplicar ejercicios. |
| Monitorización · alertas-silencios | Procedencia, deduplicación, contraste y triaje; ausencia en un índice no implica ausencia de alerta. |
| Monitorización · retencion-registros | Plazos, privacidad, minimización y políticas reales de cada fuente; no deducir cumplimiento. |
| Monitorización · disponibilidad-servicio | Lectura de guías de continuidad y disponibilidad, prueba autorizada y reversible. |
| Monitorización · observabilidad-panel | Conservar prácticas de visualización; distinguir métrica de presentación. |
| Monitorización · anomalias-eventos | Contraste de señales, detección y registro, sin técnicas de explotación. |
| Riesgos · control-riesgo | Identidad, cifrado, privacidad y proporcionalidad de controles. |
| Riesgos · impacto | Severidad publicada vs exposición real desconocida; CVSS 2/3/4 con emisor/rol, CWE no es por sí mismo gravedad. |
| Riesgos · dependencia-critica | Cadena de suministro, fabricante/componente, firmware y ciclo de vida declarado. |
| Riesgos · continuidad-prueba | Distinguir restauración ensayada de continuidad prevista. |
| Riesgos · remediacion | Actualizaciones, certificados, criptoagilidad y PQC, verificación en entorno de ensayo. |
| Riesgos · priorizacion | Contrastar KEV, CVSS, versiones afectadas y contexto; sin ranking automático deducido de recuentos. |

**Conectar, no fusionar físicamente:** integridad ↔ respaldo ↔ continuidad; redundancia ↔ disponibilidad ↔ continuidad; métricas ↔ observabilidad ↔ capacidad; dependencia-nodo ↔ dependencia-crítica; actualización ↔ remediación ↔ priorización. Lecturas transversales, no nuevos ejes puntuables.

## Ejemplos del corte
- Fedora Bodhi FEDORA-2026-109b22ab62; SecDB Alpine v3.25 libbsd/fish; DSA-6727-2 sudo: ciclo de versión/distribución. Son referencias, no instalación observada.
- CERT-FR CERTFR-2026-DUR-001 y guía DDoS de CERT-EU: continuidad/disponibilidad. CERTFR-2021-DUR-001 y guías de autenticación/DMARC de CERT-EU: acceso/correo.
- CERT-EU SWP_17-002 (Lateral Movements): orientación documental para detección/cotejo, no evidencia de incidentes locales.
- CISA KEV CVE-2024-21338 y NVIDIA PSIRT CVE-2026-24228: contraste de referencia, fabricante, CWE/CVSS y corrección publicada, sin confundir escalas.
- Let's Encrypt ARI/Sunlight y EFF Certbot: certificados, privacidad y derechos digitales. Lectura transversal; no convertir ética/privacidad en declaración de cumplimiento.
- Las fichas Bugzilla públicas de la 0.2.25 añaden estado, fecha, componente, release y alias CVE verificables. Aún no hay captura de producción comprobada al preparar la propuesta.

**Lagunas:** respaldo/restauración, integridad, capacidad, arranque, retención y observabilidad requieren guías específicas o pruebas de laboratorio; una ficha CVE no prueba una recuperación ni una métrica. Guías como referencias y sus condiciones; secciones/fragmentos solo una vez comprobadas edición y autorización.

## Criterio para la siguiente edición
Cada asociación de dossier explicará qué campo, referencia o coincidencia sostiene el vínculo; tipo (factual, orientativo, simulado), fecha/cobertura, qué falta y pregunta de trabajo. Mantener 4 disciplinas × 6 ramas × 6 itinerarios. No alterar destino, triaje, mundo ni pruebas narrativas. La colección RAG de tickets sigue separada de ejercicios ficticios; Puck y Mariane podrán consumirla mediante un contrato explícito y probado.
