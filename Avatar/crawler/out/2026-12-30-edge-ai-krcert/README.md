# FOX · ampliación documental Edge AI / Corea del Sur (2026-12-30)

Nueva cobertura para la cátedra y FOX NOC:

- **NVIDIA PSIRT**: [Product Security](https://www.nvidia.com/en-us/security/) y [repositorio oficial CSAF/CVE](https://github.com/NVIDIA/product-security). Jetson/Tegra, GPU, firmware, controladores y componentes de inferencia; suscripción de correo oficial (incluye selector Tegra/Jetson).
- **KISA / KrCERT/CC**: [servicio RSS oficial](https://krcert.or.kr/kr/subPage.do?menuNo=205121), cinco canales documentados (avisos de seguridad, informes/guías, vulnerabilidades, avisos generales y niveles de alerta). Conservar la lengua original y atribución al editor.

La suscripción no equivale a permiso para redistribuir boletines completos, adaptarlos o exportarlos a un RAG. NVIDIA publica datos estructurados para consumo de máquinas, pero no se ha acreditado una licencia general del corpus; KISA indica derechos reservados. Las entradas están en estado documental pendiente. Ningún alta ni consulta automática se activa, no hay nuevos permisos ni se cambia el estado de los canales existentes. Solicitar condiciones al editor el 2 de enero de 2027 junto a los restantes permisos (no usar canales de reporte de incidentes para esta solicitud).

## Integración

Compatible con el esquema de directorio y biblioteca de FOX 0.2.17–0.2.19. Desde esta carpeta, primero previsualizar; si no hay conflictos, aplicar:
```bash
python3 merge.py /opt/fox-ask-jeeves/0.2.0
sudo python3 merge.py /opt/fox-ask-jeeves/0.2.0 --apply
sudo restorecon /opt/fox-ask-jeeves/0.2.0/data/{international,permisos-canales}.json /opt/fox-ask-jeeves/0.2.0/dist/biblioteca.json
```
No altera el temporizador, el estado SQLite, los adaptadores, las fuentes activadas ni las fichas. Si la API mantiene caché de vistas, reiniciar únicamente la API de FOX en una ventana de mantenimiento. Comprobar las páginas de biblioteca por editor y suscripciones. La copia de los tres archivos originales se conserva en un directorio privado de respaldo creado por el script.

## Próxima etapa

NVIDIA: utilizar canal CSAF/CVE publicado por el fabricante en vez de recorrer HTML; normalizar identificadores de boletín, CVE, fecha, producto, versiones y referencias. KrCERT/CC: preferir sus RSS y registrar idioma coreano; enriquecer con el canal estructurado que confirme el editor. Mantener atribución, deduplicación por identificador/enlace y trazabilidad. No hacer inferencias de licencia desde el formato o la disponibilidad pública.

Taxonomía propuesta (pendiente de integrar en el motor de etiquetas): EdgeAI, Embedded, GPU, Firmware, ARM64, Cadena de suministro, Corea del Sur.

La ampliación no es un adaptador de recolección, no prueba disponibilidad de los RSS desde Camelot ni informa de incidencias en infraestructura propia.
