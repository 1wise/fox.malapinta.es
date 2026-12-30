# FOX NOC 0.2.21 — Archivo histórico
**OpenMinds / 1wise · 2026-12-30.** Complementa el observatorio documental en vivo; no modifica Labyrinth, sus VMs, los modelos ni las credenciales.

## Qué importa
| Fuente | Alcance | Publicación |
|---|---|---|
| NVD | 2002–año en curso, incluidos los identificadores anteriores en el fichero 2002. JSON 2.0 anual, META, SHA-256 y tamaño verificados; fechas, CVE, estado, CVSS, CWE y fabricante/producto. | Proyección factual pública; documentación y atribución NIST. |
| Debian | Exportación JSON del Security Tracker: paquete, CVE/aviso estable y estados/versiones por distribución. No identifica avisos sin ID estable ni garantiza todos los avisos históricos. | Índice local; no publica registros de la base masiva porque su licencia de redistribución no está confirmada. |
| Alpine | 49 combinaciones oficiales: v3.2–v3.25 y edge (v3.2 solo main). Una ficha por rama/repositorio/paquete; versiones corregidas y CVE. | CC BY-SA 4.0, atribución a Alpine Linux SecDB. |

Fuentes: [NVD Data Feeds](https://nvd.nist.gov/vuln/data-feeds) / [condiciones](https://nvd.nist.gov/developers/terms-of-use); [Debian Security Tracker](https://security-tracker.debian.org/tracker/) / [JSON](https://security-tracker.debian.org/tracker/data/json) / [consulta sobre licencia del tracker](https://lists.debian.org/debian-security-tracker/2026/09/msg00023.html); [Alpine SecDB](https://secdb.alpinelinux.org/) / [licencia CC BY-SA](https://secdb.alpinelinux.org/license.txt).

Se conserva exclusivamente información factual, no los cuerpos de documentos, ni notas ni configuraciones ejecutables. La base no suma automáticamente sus conteos a los de la ventana reciente (una vulnerabilidad puede aparecer en varias fuentes, paquetes, versiones o vistas). No es una lista de incidentes del Guild ni de casos formativos del Laberinto.

## Operación
- Instalación sobre 0.2.20, con o sin la corrección previa de Fedora. Guarda copia verificable del código y Nginx; no toca la base existente. Reutiliza la cuenta de servicio y su presupuesto de proveedor.
- El archivo mantiene un índice SQLite independiente, paginación real de 50 fichas, búsqueda de CVE exacto y por identificador/título. Los proveedores independientes se consultan en paralelo, una partición por ronda. No hay máximo global de fichas. El presupuesto compartido excluye consultas simultáneas contra el mismo proveedor, conserva 11 minutos y pausa 403/429. NVD obtiene el META y descarga el fichero solamente si cambió. Un error no elimina el último lote válido.
- Con 25 años NVD (2026) y 49 canales Alpine, el primer recorrido puede llevar horas, más si el proveedor tarda o pausa. No se presume que esté completado el 1 de enero. Los archivos antiguos se refrescan semanalmente, los actuales y Debian diariamente, además del crawler en vivo. Se comprueba el año en curso de NVD; si no existe todavía, se marca 404 y vuelve a comprobar después de un día. Nuevas ramas Alpine requieren actualizar inventario oficial de fuentes.
- Ambas webs consultan la misma base: https://fox.ask-jeeves.pro/noc-archivo.html y https://fox.malapinta.es/noc-archivo.html, con JSON paginado, enlaces al editor, y cobertura por lote. Debian muestra estado agregado, **no sus registros**.
- La exportación pública genera JSONL por fuente/lote con ficheros limitados a 10.000 filas y 16 MiB, manifiesto, hashes por fila/fichero y licencia por fuente. No se genera un único fichero gigante. La edición Git se incorpora a `feeds/fox-archivo/current` en la rama `datos/fox-observatorio` sin alterar el feed anterior. El exportador diario (03:05 UTC) prepara un corte atómico; el publicador existente (03:20 UTC) verifica y publica. El manifiesto tiene fecha propia; un éxito de publicación no demuestra que todos los lotes estén completos. Si no hay archivo válido, continúa la publicación normal del observatorio.
- Proyección CC BY 4.0 solo de aportaciones originales FOX; Alpine conserva BY-SA y NVD su atribución. Para Debian, incorporación al Git requerirá confirmar permiso y cambiar deliberadamente la política.

## Comprobar
```bash
systemctl list-timers 'fox-history-*' --all
sudo journalctl -u fox-history-tick.service -n 30 --no-pager
curl -fsS https://fox.ask-jeeves.pro/noc-archivo.json | python3 -c 'import sys,json; d=json.load(sys.stdin); print("Públicas",d["totalDistinct"],"Debian local",d["localOnlyCount"],"Lotes",len(d["partitions"]))'
```
Consulta Debian local como usuario de servicio:
```bash
cd /opt/fox-ask-jeeves/0.2.0
sudo -u fox-crawler .venv/bin/python -m fox_archive.archive lookup --source debian --q CVE-2026-1234
```
Una vez exista una primera partición pública, el operador puede preparar una edición antes de la hora programada:
```bash
sudo systemctl start fox-history-export.service
/opt/fox-ask-jeeves/0.2.0/bin/fox-publish-feed "$HOME/fox-observatorio-data" --publish
```
No ejecutar bucles de reintento manual; si el proveedor devuelve 403/429, investigar sus condiciones antes de reactivar el canal. No se publican archivos descargados ni la base SQLite.

## Pruebas
139 pruebas automatizadas sobre la etapa 0.2.21, con fixtures sintéticos y validación offline de fuente, límites, hashes, rollback, paginación, privacidad de Debian y presupuesto compartido. No se ha descargado en esta validación el corpus real completo; el primer ciclo de Camelot acredita ejecución y cobertura real.

Prueba de escala sintética: 50.000 registros en 3,89 s de importación; página 1000 (50 resultados) en 0,007 s; exportación y doble verificación de 50.000 registros en 4,93 s en el entorno de prueba. No son tiempos medidos en Camelot.

### Corrección de enrutamiento
Las rutas HTTPS del archivo usan coincidencias exactas y URI upstream explícita, con prueba independiente de HTML/JSON en la API privada y en cada vhost. No se altera ninguna otra ruta. Si un chequeo falla, imprime la URL y su código HTTP y revierte código y Nginx.

La verificación HTTPS aguarda hasta 15 sondeos locales tras la recarga asíncrona de Nginx; conserva el rollback y ofrece diagnóstico limitado si persiste el 404.
