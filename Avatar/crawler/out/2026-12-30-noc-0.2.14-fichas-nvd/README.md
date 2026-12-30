# FOX NOC 0.2.14 — fichas NVD legibles

Requiere NVD general 0.2.13. No modifica configuración, intervalo, SQLite ni cursor NVD. Regenera ambas webs desde los datos ya almacenados, sin nuevas solicitudes ni reinicio de la ronda documental.

- Lista y ficha individual: estado NVD, fecha original de modificación, puntuaciones CVSS con fuente emisora, productos citados y CWE cuando consten. Elimina el mensaje incorrecto «referencia documental sin ficha API adicional» para NVD y SecDB.
- Nuevas capturas NVD: nombres de fabricante y producto procedentes de los campos estructurados `affected` y de criterios CPE marcados `vulnerable: true` (sin inferir condiciones o versiones locales); identificadores CWE debidamente formados. Títulos y búsqueda con producto cuando se dispone de él. Las puntuaciones originales, productos y CWE también se proyectan de forma limitada al RAG.
- Capturas antiguas: sus puntuaciones y fechas se muestran inmediatamente. Si no contienen producto/CWE, se indica expresamente; no se inventan ni se duplican solicitudes a NVD. Cuando exista una coincidencia por identificador CVE con CISA KEV ya recopilado, se muestra su referencia, separada y atribuida.
- Los datos documentales no significan detección local y no constituyen una valoración técnica del Guild. Ver [NVD CVE API](https://nvd.nist.gov/developers/vulnerabilities), [condiciones](https://nvd.nist.gov/developers/terms-of-use). No se publican cuerpos de terceros, vectores ni instrucciones de explotación.

101 pruebas offline: casos sintéticos antiguos/nuevos, búsqueda CWE/producto, enlace CISA y verificación de ambos renderizadores. El instalador comprueba huellas y ambas vistas HTML, espera el tick en curso y reanuda el timer después de comprobar la publicación.
