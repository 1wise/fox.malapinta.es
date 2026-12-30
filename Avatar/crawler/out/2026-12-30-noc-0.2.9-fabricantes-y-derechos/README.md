# FOX NOC 0.2.9 · fabricantes y derechos digitales

Sobre 0.2.8, se añaden ocho canales, 14 en total. La primera capa de información sigue siendo documental y formativa.

| Canal | Procedencia | Alcance comprobado |
|---|---|---|
| EFF | [RSS](https://www.eff.org/rss/updates.xml), [política de copyright](https://www.eff.org/copyright) | 50 referencias; CC BY 4.0 para originales de EFF salvo excepciones |
| Let's Encrypt / ISRG | [RSS del blog](https://letsencrypt.org/feed.xml) | 127 referencias; título, fecha y enlace. No se atribuye licencia general de textos por la licencia MPL del repositorio |
| Intel | [índice CSAF oficial](https://github.com/intel/security-center/tree/main/advisories), [licencia CC BY-ND 4.0](https://github.com/intel/security-center/blob/main/LICENSE.MD) | 315 identificadores y enlaces originales verificados; no se descargan ni adaptan los CSAF |
| AMD, Arm, Oracle, MongoDB, Red Hat | [NVD API](https://nvd.nist.gov/developers/vulnerabilities), [condiciones y atribución](https://nvd.nist.gov/developers/start-here) | Consultas documentadas por nombre de fabricante, 14 días de publicaciones, hasta 200 coincidencias por canal; sólo se indexa la referencia si NVD incluye un enlace al dominio/ruta oficial del fabricante. Se muestra el enlace, no se abre ni se copia su texto. |

Intel: la licencia ND se respeta mediante identificadores factuales y enlace, no se transforma ni redistribuye la obra. EFF y Let’s Encrypt aportan una perspectiva documental de derechos digitales, certificados, gobernanza y PostQuantum, no alertas de incidentes locales. Las fichas NVD no son feeds directos de esos fabricantes: tienen procedencia NVD/NIST y referencia al editor. La API directa de Red Hat sigue desactivada después de su HTTP 403. Un fabricante referenciado en NVD no implica que todos sus productos estén afectados. No se copian descripciones, versiones afectadas ni instrucciones técnicas; las referencias se destinan a orientación de mantenimiento. El aviso de no aval de NVD figura en ambas webs.

El alcance es incremental, no histórico exhaustivo: el índice Intel se limita al listado de GitHub de hasta 1.000 entradas, NVD señala si el resultado está parcialmente paginado, la ventana pública global sigue siendo 2.000 con reserva por canal. El histórico se conserva en SQLite. EFF y Let's Encrypt admiten hasta 200 elementos RSS por lectura. La misma taxonomía y proyección es visible en FOX Ask-Jeeves, Guild y RAG. No se emplean modelos para etiquetar.

Se mantienen la cadencia mínima por canal de 24 h, los turnos distribuidos, la identificación del crawler y la suspensión ante 403/429 sin mecanismos alternativos. No se sigue ningún enlace de fabricante, no se contacta a personas ni se suscriben direcciones por este procedimiento. CCN/ANC/ONU mantienen sus referencias y permisos pendientes. No activamos canales sin acceso documentado.

## Despliegue
Sobre 0.2.8, `sudo bash apply.sh`. Verifica hashes, ejecuta pruebas sin red externa, espera que termine el turno actual, respalda configuración y código, instala y regenera la vista local. Arranca el timer con los 14 canales. Sin cambios en la cadencia de enriquecimiento CERT-FR, modelos ni cuentas. El crecimiento será progresivo; `sudo fox-noc status` informa de cada turno.

Código y aportaciones originales CC BY 4.0, atribución AlaWise / FOX / Avatar; no se relicencian fuentes externas.
