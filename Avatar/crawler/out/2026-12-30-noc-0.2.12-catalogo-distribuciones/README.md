# FOX NOC 0.2.12 · catálogo paginado y distribuciones Linux

Requiere 0.2.11 en Camelot. Sin cambios de credenciales, red, permisos de administrador o intervalo de proveedor (660 s y 24 h por canal). Antes de sustituir archivos, el instalador compara huellas y ejecuta las pruebas sin red. Conserva SQLite, reservas previas, fuentes suspendidas y configuración existente; añade cinco canales y restaura el estado anterior si falla la comprobación. El tick espera el turno normal.

## Consulta documental

Toda referencia **vigente, válida y publicable** se puede consultar en ambas webs. Ninguna página carga más de 30 fichas. La API conserva la forma JSON; `publicLimit: null` significa que ya no hay un techo global. Filtra por `source`, `tag`, `q` (título, editor, CVE, URL, correcciones Alpine) y `page` (sin máximo fijo, sólo páginas existentes); la ficha sigue disponible por `ficha`. Los retirados y versiones históricas se conservan en privado. No se publican raw JSON ni cuerpos completos. El RAG mantiene su selección acotada y no envía el catálogo completo a un modelo.

## Canales nuevos

| Canal | Formato | Evidencia |
|---|---|---|
| Debian DSA / DLA | RSS 1.0/RDF, 30 referencias recientes observadas por feed | https://www.debian.org/security/ · https://www.debian.org/lts/security/ |
| Fedora Bodhi | API JSON oficial, primera página de actualizaciones estables de seguridad, máximo 20 por ronda | https://bodhi.readthedocs.io/en/26.4.0/python_bindings.html |
| Alpine 3.25 main / community | Base SecDB JSON; una ficha de paquete con versiones y CVE de cada rama, no una alerta independiente por cada combinación | https://secdb.alpinelinux.org/ |

Debian y Alpine HTTP 200 en comprobación de canal; Fedora agotó el tiempo de la solicitud de comprobación, se activa la primera consulta delimitada desde Camelot; el estado no se declara exitoso antes de la respuesta. No se consulta el portal Alpine masivamente ni se recorren enlaces de alertas o listas de correo. No se inventan fechas de avisos Alpine; la fecha de observación se registra aparte. No se publica contenido de terceros sin una licencia aplicable. Licencias con atribución: Debian web MIT o GPL-2+ según edición (sólo identificadores y datos factuales, no correos); Fedora CC BY-SA 4.0 por defecto sujeto a exclusiones (sólo metadatos); Alpine SecDB CC BY-SA 4.0, fuente y licencia en cada ficha y salida RAG. No se aplica la licencia CC BY 4.0 de FOX a material ajeno. La ronda de Fedora es reciente, no un histórico completo; se acumulan avisos válidos sucesivos.
