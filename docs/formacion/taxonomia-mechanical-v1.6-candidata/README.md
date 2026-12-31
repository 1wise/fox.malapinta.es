# FOX Cátedra · Mechanical Intelligence — taxonomía 1.6 (candidata)
**Revisión previa para Avatar y Ei. No instalada ni activa. No reemplaza el motor ni el índice.**
## Base comprobada (31/12/2026)
- Nube v1.5.0, 140 IDs vigentes, configuración SHA-256 fbb80a04fa15331bc8776c802c68fddb0a23e1fd105626eaf933ad9a40f9335e.
- Observatorio: 18.690 referencias, 18.480 enriquecidas (210 pendientes), corte web 14:55 UTC. Archivo: 467.488 registros NVD/Alpine públicos, todos indexados. No sumar como incidentes; los corpus pueden solaparse.
- 130 de 140 etiquetas aparecen en al menos un corpus, 109 en observatorio y 85 en archivo. 39 quedan agrupadas como “Editores y otras etiquetas”; no están perdidas.
- Datos Git estable 3538094730e373aac467320766387c15a6b7cf16: observatorio 17.437 y archivo 355.958 referencias. **Anterior a la web**, trabajar sobre ese commit o nueva instantánea verificada.
- Mapa aprobado v2: 48 ramas (24 fundamentos + 24 hardware), cuatro disciplinas, 67 conexiones. SHA-256 dcfc224b00f3cdf61ca26dad920467b21f12e44e50e74f1e3d22859ab64ead35. Datos norte, Sistemas este, Monitorización sur, Riesgos oeste. Complementos Datos ↔ Monitorización y Sistemas ↔ Análisis de riesgos.
## Modelo de tres capas independientes
1. **Etiqueta canónica y grupo de navegación.** ID exacto, nombre localizable, grupo primario único. Mantener los 140 IDs y el caso exacto de PostQuantum; no usar el texto visible como identificador. Alias por términos completos con contexto. Intel/NVIDIA pueden ser editor, producto o mención; registrar su rol.
2. **Cátedra.** Cada rama tiene ID estable, disciplina, capa, ancla de fundamentos (hardware), etiquetas primarias y relacionadas. Los IDs originales tag y studyTags se conservan. Relaciones N:M, índice inverso. Afinidad o lectura transversal no son causalidad ni acreditación.
3. **Ficha documental.** inputCommit, recordId, rowSha256, URL, editor, fecha, licencia y hechos documentados. Propuesta editorial y evidencia de etiqueta son sidecar; no reescriben fila ni SHA. La rama aporta estructura de lectura, no hechos adicionales ni evidencia acreditada de juego.
## Grupos propuestos
| Grupo | Función |
|---|---|
| disciplinas | 4 facetas de orientación; no clasificación de personas |
| tipoFuente, canal, estadoDocumental | Filtros de procedencia, no competencia demostrada |
| derechos | Alcance de uso y procedencia |
| entidades-productos-editores, ecosistemas | Fabricante/distribución/editor; el rol y campo de origen se distinguen |
| hardware, tecnologia | Componentes, arquitectura, software, interfaces |
| operaciones | Respaldo, integridad, mantenimiento, capacidad, remediación |
| temas | Conceptos transversales, PostQuantum, derechos digitales |
| evaluacionDocumentada | CVE, CWE y CVSS/severidad del editor; no evaluación local |
Los 140 IDs existentes se asignan una sola vez a 12 grupos. Proponemos **40 IDs específicos de hardware**, separados en estado candidate_not_active: RAM/VRAM, persistencia, particiones, ECC, NVMe/SATA/RAID, UEFI/TPM/microcódigo, SoC/RISC-V/NPU, sensores, SMART, EDAC/RAS, PCIe/AER, BMC/IOMMU, degradación, energía y custodia. Las 40 propuestas anteriores de v1.4 permanecen pendientes; no se activan de oficio. Evitar GPT sin contexto de particiones, SMART sin disco, ECC sin memoria, UPS sin alimentación y DMA sin contexto técnico.
## Interpretación TypeScript
El JSON catedra-mechanical-map-v1.6-candidate.json compila 48 ramas, 67 conexiones, 180 IDs (140 existentes + 40 candidatos) y el índice inverso. mechanical-intelligence.ts valida el contrato y produce una salida determinista, sin llamadas de red ni IA.
- Facetas generales (monitorizacion, riesgos, cert, alertas, nvd, cwe...) permiten filtrar, **no asignan rama directa por sí solas**. Eso explica por qué Monitorización y Riesgos etiquetan casi todas las alertas.
- Una etiqueta primaria con razón léxica trazable en campo pertinente o razón estructurada validada sugiere rama semántica directa, no hecho operativo. Términos amplios como capacidad/acceso/registro requieren otra pista cualificada.
- Etiquetas relacionadas, de origen, de colección o sin evidencia sólo aportan navegación/revisión. La lista plana del corte Git no contiene prueba por campo: no es clasificación directa.
- Los 40 IDs nuevos no se usan como etiquetas activas hasta aprobar registro, alias y muestras. 20 de las 24 ramas hardware necesitan vocabulario nuevo para una correspondencia específica directa; sus anclas permiten navegar entretanto.
- Orden estable, deduplicación, trazabilidad; no se suma severidad ni se adivina perfil. No se ejecutan instrucciones de fuentes, no se llama a modelos, no se fuerza un desenlace. Un modelo puede redactar/contrastar una orientación a partir de esta selección, nunca inventar un dato factual.
- Ejemplo: NVIDIA + CVSS + riesgos por defecto son facetas; GPU mencionada en producto afectado orienta hw-arquitectura, no acredita daño. NVMe pendiente no se activa. Respaldo no implica hardware.
- Alias de los contratos existentes data → datos, systems/sys → sistemas, monitor → monitorizacion, penetration/risk_analysis → analisis_riesgos (el ID vigente de nube es riesgos). No cambia el esquema de partidas.
- Salida pending_human_review. Razones human-reviewed sólo emitidas por revisores autorizados, jamás aceptar automáticamente la afirmación de un modelo.
## Validación y fase siguiente
Tests TypeScript superados: 140 IDs, 48 ramas, 67 conexiones, índices inversos, deduplicación, facetas, alias candidatos inactivos, hardware sin evidencia, huella y anclas. Falta cotejar falsos positivos/negativos por fuente antes de activar candidatos, y publicar un índice derivado versión nueva en /srv, sin tocar hashes de filas originales.
Las órdenes para Avatar y Ei van en archivos separados y **son borradores pendientes de aprobación**. Las dos capas se fusionan por triple de procedencia tras revisión humana.
