# FOX · Cátedra — ampliación hardware

**Propuesta de revisión · no activa ni publicada**

La infraestructura física es la base de las cuatro disciplinas. Se proponen seis subramas hardware por disciplina y conexiones editoriales con el árbol aprobado; no se sustituyen las 24 ramas, los 144 itinerarios ni las 288 fichas existentes. Los seis pasos comunes se pueden emplear en prácticas nuevas sin atribuirles fichas Atlas que todavía no existen.

## Regla común de medición

Distinguir especificación nominal (capacidad, arquitectura, tensión de diseño, tolerancias y límites del fabricante) de magnitud variable observada (temperatura, voltaje, frecuencia, potencia, RPM, errores, latencia), así como alarmas y umbrales configurados. Registrar dispositivo exacto, fecha, unidad, calibración o fuente, intervalo, condiciones de carga, línea base y límite de referencia. Un sensor ausente no equivale a cero; un contador puede reiniciarse; una alerta no prueba una intrusión. No hay un umbral universal válido para todos los equipos.

## Método, alcance y responsabilidad

Capa transversal propuesta; no asigna fichas nuevas ni inventa alertas. Mediciones de solo lectura o ensayos en equipos propios aislados, con autorización, límites del fabricante, datos ficticios y reversión. No diagnosticar personas ni forzar desenlaces.

Observar → formular hipótesis → reunir evidencia → contrastar → proponer acción reversible → defender. La supervisión de hardware incluye reglas de seguridad eléctrica y de temperatura, privacidad del inventario, y un plan de recuperación. Una prueba de penetración sólo comprueba controles autorizados de un entorno de laboratorio propio, con alcance, criterios de parada y sin dañar equipos o datos. Los modelos reciben documentación, no secretos ni números de serie.

## N · Datos

### Memoria volátil: DRAM, SRAM, caché, VRAM, swap

- **Obligación:** Diferenciar capacidad instalada, disponible, residente y memoria virtual; explicar persistencia y pérdida de datos.

- **Evidencia / práctica:** Capacidad, topología, presión/uso RAM y mapa de memoria. No extraer memoria de terceros.

- **Árbol vigente:** [capacidad-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=capacidad-datos) · **Complemento:** [metricas-umbral](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=metricas-umbral)

### Memoria no volátil: ROM, EEPROM, flash, HDD, SSD, eMMC

- **Obligación:** Distinguir retención, persistencia, desgaste y datos en reposo; no confundir ROM con almacenamiento reescribible.

- **Evidencia / práctica:** Ficha técnica, capacidad física/lógica, tipo de medio y respaldo.

- **Árbol vigente:** [integridad-copia](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=integridad-copia) · **Complemento:** [retencion-registros](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=retencion-registros)

### Particiones, sectores, GPT/MBR, volúmenes y montajes

- **Obligación:** Administrar geometría lógica y física, alineación, particiones, LVM/RAID y sistemas de archivos con recuperación prevista.

- **Evidencia / práctica:** Mapa de discos y particiones, UUID/etiquetas, capacidad y dependencias; práctica en imagen desechable.

- **Árbol vigente:** [esquemas-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=esquemas-datos) · **Complemento:** [observabilidad-panel](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=observabilidad-panel)

### Integridad, ECC, checksum, errores de almacenamiento

- **Obligación:** Diferenciar error físico, corrupción lógica y fallo de integridad; cotejar copias.

- **Evidencia / práctica:** Hash de fichero propio, lectura de registros ECC/SMART si disponibles y restauración de prueba.

- **Árbol vigente:** [integridad-copia](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=integridad-copia) · **Complemento:** [anomalias-eventos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=anomalias-eventos)

### Flujo y rendimiento de datos: buses, colas, latencia, ancho de banda

- **Obligación:** Medir el flujo y distinguir capacidad de almacenamiento de velocidad; documentar cuellos de botella.

- **Evidencia / práctica:** IOPS, bytes/s, tiempos de espera y utilización medidos con carga no destructiva.

- **Árbol vigente:** [capacidad-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=capacidad-datos) · **Complemento:** [metricas-umbral](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=metricas-umbral)

### Ciclo físico de datos, copias, recuperación, retirada y sanitización

- **Obligación:** Planificar disponibilidad y retirada según medio y sensibilidad; comprobar restauración.

- **Evidencia / práctica:** Inventario, política de retención, prueba de recuperación y constancia de retirada; no borrar medios de producción.

- **Árbol vigente:** [respaldo-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=respaldo-datos) · **Complemento:** [retencion-registros](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=retencion-registros)

## E · Sistemas

### Arquitecturas CPU/SoC, x86-64, ARM, RISC-V; GPU/NPU

- **Obligación:** Inventariar ISA, núcleos/hilos, aceleradores, memoria y compatibilidad de sistema y software.

- **Evidencia / práctica:** Inventario anonimizado, compatibilidad del SO, topología y requisitos del modelo.

- **Árbol vigente:** [capacidad-sistema](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=capacidad-sistema) · **Complemento:** [impacto](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=impacto)

### Placa, chipset, DDR/ECC, NUMA y controladores

- **Obligación:** Relacionar zócalos, canales de memoria, buses y controladores; reconocer compatibilidades.

- **Evidencia / práctica:** Esquema del equipo, documentación del fabricante, inventario de dispositivos.

- **Árbol vigente:** [dependencia-nodo](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=dependencia-nodo) · **Complemento:** [dependencia-critica](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=dependencia-critica)

### BIOS/UEFI, firmware, microcódigo, ACPI, TPM y cadena de arranque

- **Obligación:** Explicar descubrimiento y arranque, distinguir configuración del firmware de SO; preparar recuperación.

- **Evidencia / práctica:** Versiones, inventario, modo de arranque y ruta de recuperación documentada.

- **Árbol vigente:** [arranque-configuracion](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=arranque-configuracion) · **Complemento:** [control-riesgo](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=control-riesgo)

### Discos, controladoras SATA/SAS/NVMe, RAID y reposición

- **Obligación:** Dimensionar y configurar almacenamiento con respaldo, compatibilidad, disponibilidad y reversión.

- **Evidencia / práctica:** Mapa de dispositivos, volúmenes, plan de reposición y restauración en laboratorio.

- **Árbol vigente:** [redundancia-servicio](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=redundancia-servicio) · **Complemento:** [continuidad-prueba](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=continuidad-prueba)

### Alimentación, refrigeración, disipación, UPS, rack y entorno

- **Obligación:** Dimensionar potencia y disipación según equipo y carga; planificar contingencia.

- **Evidencia / práctica:** Ficha técnica, topología eléctrica externa, sensores de sólo lectura; no intervenir tensión de red.

- **Árbol vigente:** [capacidad-sistema](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=capacidad-sistema) · **Complemento:** [impacto](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=impacto)

### PCIe, USB, NIC, interfaces, controladores, virtualización y embedded

- **Obligación:** Comprobar compatibilidad y aislamiento entre dispositivo, driver, VM, host y periférico.

- **Evidencia / práctica:** Inventario, versión del driver, configuración declarada y prueba de servicio autorizada.

- **Árbol vigente:** [actualizacion-sistema](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=actualizacion-sistema) · **Complemento:** [remediacion](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=remediacion)

## S · Monitorización

### Sensores físicos: temperatura, tensión, corriente, potencia, ventilación

- **Obligación:** Identificar sensor y unidad; comparar límites del fabricante con realidad medida.

- **Evidencia / práctica:** °C, V, A, W, RPM, ambiente, estado de sensores y alarmas. No inferir ubicación por número.

- **Árbol vigente:** [metricas-umbral](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=metricas-umbral) · **Complemento:** [capacidad-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=capacidad-datos)

### Memoria y RAS: ECC, EDAC, errores corregibles e incorregibles

- **Obligación:** Distinguir cobertura de detección de ausencia de errores; correlacionar tendencias.

- **Evidencia / práctica:** Contadores EDAC/RAS disponibles, tipo, timestamp, tasa, registro de reinicios.

- **Árbol vigente:** [anomalias-eventos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=anomalias-eventos) · **Complemento:** [integridad-copia](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=integridad-copia)

### Salud HDD/SSD/NVMe: SMART, errores, desgaste y temperatura

- **Obligación:** Interpretar métricas según fabricante sin convertir una predicción en garantía.

- **Evidencia / práctica:** Temperatura, horas de encendido, avisos críticos, errores, porcentaje de vida estimada.

- **Árbol vigente:** [alertas-silencios](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=alertas-silencios) · **Complemento:** [respaldo-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=respaldo-datos)

### CPU/GPU: carga, MHz, throttling, energía, VRAM

- **Obligación:** Explicar limitación térmica o energética frente a carga, no solo uso porcentual.

- **Evidencia / práctica:** Frecuencia, utilización, throttling, memoria, temperatura, potencia por intervalo medido.

- **Árbol vigente:** [metricas-umbral](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=metricas-umbral) · **Complemento:** [capacidad-datos](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=capacidad-datos)

### Buses y enlaces: PCIe AER, NIC, retransmisiones y errores

- **Obligación:** Medir pérdida/calidad de enlace e identificar el dispositivo; distinguir fallo de red de dispositivo.

- **Evidencia / práctica:** Velocidad negociada, contadores de enlace, errores AER, pérdida y latencia observadas.

- **Árbol vigente:** [disponibilidad-servicio](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=disponibilidad-servicio) · **Complemento:** [fuentes-contraste](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=fuentes-contraste)

### Estado del equipo: línea base, reinicios, BMC/UPS y mantenimiento

- **Obligación:** Registrar estados nominales, variaciones, ventanas de mantenimiento y correlación de eventos.

- **Evidencia / práctica:** Tiempo de actividad, estado eléctrico/UPS, logs de hardware y sello temporal; no publicar seriales.

- **Árbol vigente:** [retencion-registros](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&theme=retencion-registros) · **Complemento:** [registro-cambios](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&theme=registro-cambios)

## O · Análisis de riesgos

### Firmware, microcódigo, cadena de confianza y recuperación

- **Obligación:** Identificar componentes raíz de confianza, actualizaciones legítimas y recuperación documentada.

- **Evidencia / práctica:** Versiones, boletines, firmas y estado de configuración; simulación de cambio autorizado.

- **Árbol vigente:** [control-riesgo](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=control-riesgo) · **Complemento:** [arranque-configuracion](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=arranque-configuracion)

### Acceso físico, inventario, custodia y manipulación

- **Obligación:** Modelar acceso autorizado, puertos, dispositivos y límites de confianza sin suponer atacante.

- **Evidencia / práctica:** Inventario, política de custodia y revisión de configuración en banco propio.

- **Árbol vigente:** [control-riesgo](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=control-riesgo) · **Complemento:** [control-acceso](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=control-acceso)

### DMA/IOMMU, dispositivos externos, BMC y zonas de confianza

- **Obligación:** Reconocer exposición y comprobar defensas configuradas, sin intentar eludirlas.

- **Evidencia / práctica:** Estado de aislamiento, inventario de interfaces, segmentación y documentación del fabricante.

- **Árbol vigente:** [dependencia-critica](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=dependencia-critica) · **Complemento:** [dependencia-nodo](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=dependencia-nodo)

### Datos residuales, memoria, cifrado y retirada de medios

- **Obligación:** Evaluar sensibilidad y políticas de reutilización/retirada; distinguir cifrado de borrado comprobado.

- **Evidencia / práctica:** Plan de disposición, acta y prueba de recuperación de datos ficticios en medios de laboratorio.

- **Árbol vigente:** [impacto](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=impacto) · **Complemento:** [capacidad-sistema](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=capacidad-sistema)

### Fabricantes, cadena de suministro, PSIRT, obsolescencia y boletines

- **Obligación:** Cotejar versión exacta, componente afectado, parche y dependencia; separar anuncio de compromiso real.

- **Evidencia / práctica:** Boletín oficial CSAF/CVE, inventario de versión, compatibilidad y priorización.

- **Árbol vigente:** [priorizacion](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=priorizacion) · **Complemento:** [actualizacion-sistema](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=actualizacion-sistema)

### Disponibilidad física: degradación, calor, energía, fallos comunes

- **Obligación:** Comparar continuidad, redundancia y recuperación con costes y exposición; definir límites seguros.

- **Evidencia / práctica:** Simulación de degradación o pérdida usando registros ficticios; plan de retorno.

- **Árbol vigente:** [continuidad-prueba](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&theme=continuidad-prueba) · **Complemento:** [redundancia-servicio](https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&theme=redundancia-servicio)

## Ejemplo integrado: una nueva unidad de almacenamiento

Datos prepara capacidad y particionado en imagen de laboratorio y comprueba recuperación. Sistemas verifica compatibilidad y diseña montaje/servicio. Monitorización recoge salud y latencia antes y después, con fuente y escala. Análisis de riesgos evalúa el riesgo de pérdida, permiso, restauración y retirada del medio. Cada disciplina presenta su propia evidencia y utiliza la de su par complementario. La unidad no se declara segura únicamente porque un contador sea normal.

## Bibliografía primaria para fichas futuras

- [Linux Kernel · hwmon / unidades y sensores](https://docs.kernel.org/hwmon/sysfs-interface.html)

- [Linux Kernel · RAS y EDAC](https://docs.kernel.org/admin-guide/RAS/main.html)

- [Linux Kernel · estadísticas de I/O](https://docs.kernel.org/admin-guide/iostats.html)

- [Linux Kernel · PCIe AER](https://docs.kernel.org/PCI/pcieaer-howto.html)

- [NVM Express · salud, errores y telemetría](https://nvmexpress.org/resource/features-for-error-reporting-smart-log-pages-failures-and-management-capabilities-in-nvme-architectures/)

- [UEFI Forum · índices de especificaciones (referencia, no redistribución)](https://uefi.org/specifications)

- [NIST SP 800-193 · resiliencia de firmware](https://csrc.nist.gov/pubs/sp/800/193/final)

- [NIST SP 800-88 Rev. 2 · sanitización de medios](https://csrc.nist.gov/pubs/sp/800/88/r2/final)

Los boletines y especificaciones de fabricantes se enlazan, se atribuyen y se usan de acuerdo con sus condiciones; no se copia su contenido íntegro en las fichas. Las alertas Intel, AMD, ARM, NVIDIA y otras se relacionarán por componente, versión, CWE/CVE o estado observado, nunca por asociación inventada. Las capacidades del hardware y de los sensores varían según la plataforma.
