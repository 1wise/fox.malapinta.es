# FOX NOC 0.2.17 · cobertura China, India y Rusia

Instalador compatible con 0.2.15 o 0.2.16; incluye el contador de fichas únicas y la revisión RSS Debian. Conserva base, cursores, credenciales, restricciones, y pausa de 11 minutos por proveedor. No se cambia el sistema ni se contacta a ningún editor.

**Seis editores en el directorio y biblioteca, dos nuevos canales de producción (22 total):**
- **openEuler:** índice oficial [OSV all.json](https://repo.openeuler.org/security/data/osv/all.json), [licencia CC BY 4.0](https://repo.openeuler.org/security/data/osv/License.txt) excepto terceros. Muestra HTTP 200, 11.505 filas, 667.291 bytes; se deduplica por OESA, no hay techo de referencias. Enriquecimiento mediante [archivo OSV por ecosistema](https://google.github.io/osv.dev/data/) documentado, 22.573.742 bytes descargados y 10.583 registros válidos, todos con CVE en upstream, uno retirado; se preserva el estado retirado. Se coteja con índice del editor, se archiva el original privado y se proyectan CVE, paquete, versiones corregidas, fecha y procedencia; no se atribuye contenido de terceros a openEuler. Si el espejo no cubre o es anterior al índice, recuperación directa de JSON oficial por proveedor, sin techo global. Límites técnicos de bytes y extracción sin escritura de rutas para proteger el host.
- **ALT Linux:** [ALTRepo](https://rdb.altlinux.org/api/docs) API pública de ALT-SA, HTTP 200 muestra 10 avisos, total informado 32. Páginas de 20 hasta completar; se preservan metadatos factuales únicamente (ID/fecha/rama/paquete/versión). El software API declara AGPLv3; no se presume licencia de la narrativa o información de terceros. No equivale a todo ALT-PU/ALT-BU.
- **CNNVD:** directorio XML, acceso y condiciones por confirmar. No se activa automatización.
- **CERT-In:** política exige permiso para reproducción; registro documental y enlaces oficiales.
- **BOSS GNU/Linux:** canal de mantenimiento, solicitar formato de avisos y condiciones.
- **FSTEC/BDU:** directorio pendiente de verificación del canal y derechos. No se hace crawling.

La portada, permisos y biblioteca muestran las seis fuentes y distinguen estados activos/pendientes. No se publican textos íntegros de terceros. 111 pruebas offline más validación real del archivo OSV; comprobación de ambas webs antes de iniciar el siguiente tick. La campaña de autorización institucional se prepara para el 2 de enero; no se contacta a terceros con este instalador.
