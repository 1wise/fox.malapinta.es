# FOX NOC 0.2.20 · NVIDIA PSIRT

NVIDIA publica [CSAF y CVE para tratamiento automatizado](https://www.nvidia.com/en-us/security/) en [su repositorio oficial](https://github.com/NVIDIA/product-security). Sus índices anuales CSV 2022–2026 contienen los campos estructurados necesarios para una ficha factual: CVE, boletín, producto, versiones afectadas y corregidas, CWE y puntuación/severidad del fabricante. La importación conserva variantes de producto, agrupa por boletín/CVE y enlaza al documento CSAF y registro CVE originales. No descarga cuerpos Markdown, no copia descripciones, ni vectores CVSS. No asigna fecha de publicación si el índice no la informa.

- Cinco índices comprobados; 961 fichas boletín/CVE en la muestra del 30-12-2026. Son recuentos de catálogo del editor, no incidentes propios.
- No hay tope de fichas. Los datos se descargan conforme al presupuesto existente por proveedor, con ETag/Last-Modified, pausa ante 403/429, y recambio de instantánea solo si se valida íntegramente.
- Los archivos CSAF y CVE quedan enlazados para consulta directa. No se afirma que se haya descargado o cotejado cada JSON individual.
- Misma instantánea para ambas webs; fichas enriquecidas, etiquetas NVIDIA/Edge AI/Embedded/GPU/Firmware por evidencias y disponibilidad para el RAG documental.
- El exportador Git incluye hechos de producto y CVE, no cuerpos de alertas. La licencia CC BY 4.0 cubre nuestras aportaciones originales; el texto editorial de NVIDIA permanece excluido y pendiente de permiso. KrCERT/CC mantiene sus cinco RSS registrados, no habilitados.

## Despliegue
Requiere FOX 0.2.19 y el exportador Git v1 previamente instalado. El paquete valida las huellas de la versión base, aplica sobre copia y ejecuta pruebas antes del cambio. No toca el Laberinto, modelos, VM, ni SQLite histórico. Reanuda los temporizadores y conserva copias de código/configuración. El histórico 2027 se incorporará al publicarse su índice.

```bash
sudo bash apply.sh
```

No son miles de consultas: cinco índices anuales, respetando el intervalo por proveedor GitHub. Las fichas se incorporan durante las siguientes rondas del temporizador. No forzar el ritmo.
