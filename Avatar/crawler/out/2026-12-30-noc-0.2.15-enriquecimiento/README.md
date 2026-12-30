# FOX NOC 0.2.15 · enriquecimiento documental sin techo de fichas

Requiere 0.2.14. Conserva la base de datos, cursor NVD, intentos y suspensiones. Distintos proveedores pueden enriquecer en paralelo, cada uno con su presupuesto existente (11 min por proveedor; pausa compartida ante HTTP 403/429 y robots cuando corresponda). La consulta principal y enriquecimiento se alternan sólo cuando comparten proveedor; las demás fuentes no esperan. Sin límite global de fichas; cada página/lote es una unidad de trabajo, no un techo. Se mantienen límites técnicos por respuesta y de tasa para no saturar fuentes.

| Canal | Enriquecimiento |
|---|---|
| NVD y referencias CISA/fabricantes con CVE | API NVD `cveIds` (lotes de 50; límite oficial 100). Se reutiliza cada CVE recibido por cualquier consulta, originales JSON privados y proyección factual común. Pendientes por lotes sucesivos sin tope total. La ventana NVD se conserva; timeout transitorio reintenta después de 30 min, sin saltar 403/429. |
| CISA KEV | En el siguiente catálogo ordinario incorpora descripción y medida oficial CC0, plazos y estado ransomware. No duplicar peticiones antes del intervalo. |
| Intel CSAF | Fichero JSON oficial por referencia: SHA, fechas, revisión, título y CVE; original privado, BY-ND, no se redistribuye una adaptación. Muestra HTTP 200, CSAF 2.0 y TLP WHITE verificado. |
| Debian DSA/DLA | RSS largo oficial, texto original en privado, CVE exactos; no se presupone derecho a redistribuir el correo. |
| Fedora Bodhi | Paginación histórica persistente 20 por página sin techo global; actualiza cabecera diariamente, avanza páginas intermedias, datos factuales de compilaciones y Bugzilla. Una API cambiante no acredita un histórico completo. |
| Alpine SecDB | Mantiene las versiones y CVE por paquete; anterior error de interpretación 200 de Community se retoma en próximo turno permitido, nunca 403/429. |
| CERT-FR, CERT-EU, EFF, ISRG | Conserva API/RSS y lectura HTML original con robots y derechos documentados. No se siguen enlaces arbitrarios ni se fuerza la lectura de portales no autorizados. |

Fuentes: https://nvd.nist.gov/developers/vulnerabilities (consulta cveIds), https://github.com/intel/security-center, https://github.com/cisagov/kev-data, https://www.debian.org/security/, https://bodhi.readthedocs.io/en/26.4.0/python_bindings.html. NVD no se atribuye como autor de adaptaciones. Originales privados disponibles localmente: `sudo /opt/fox-ask-jeeves/0.2.0/.venv/bin/python -m fox_crawler.enrichment --kind nvd --ref CVE-...` desde el directorio de instalación; también intel/debian. Las referencias restantes sin vía estructurada o sin autorización no se declaran enriquecidas.

106 pruebas offline, incluido lote NVD de 52 registros en 2 solicitudes, proveedores simultáneos, Fedora 3 páginas, Intel con validación de identificador y TLP, RSS largo Debian y proyección CISA. Se modifica details.py con parche estructural preservando el intervalo local, no la configuración. Se regenera la instantánea, conserva originales y reanuda el temporizador.
