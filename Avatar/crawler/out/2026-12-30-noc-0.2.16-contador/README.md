# FOX NOC 0.2.16 — contador documental único y negociación Debian

Requiere 0.2.15. No altera base, configuración, credenciales, ritmo o cursores; no lanza un tick. Publica un contador único por referencia enriquecida, sin sumar dos veces API y contenido. Se conservan los campos anteriores por compatibilidad: enrichedCount = CERT-FR, documentCount = captura textual, structuredEnrichedCount = fichas estructuradas. totalEnrichedCount = unión de los tres; pendingEnrichmentCount = referencias restantes. En ambas webs hay detalle por fuente y última consulta documental por proveedor. Sin afirmaciones de completitud de originales ni inferencia técnica.

La ronda 13:17:28 UTC verificó NVD e Intel HTTP 200 simultáneos; Debian RSS largo HTTP 406. Los enlaces de [Debian Security](https://www.debian.org/security/) y [LTS](https://www.debian.org/lts/security/) documentan esos RSS. Se anuncia también application/rss+xml y text/plain; XML debe seguir siendo RDF validado. Una única repetición al siguiente turno ordinario del proveedor si el resultado anterior fue el 406 de 0.2.15; si vuelve a fallar, respeta 24h y no usa proxies, navegación alternativa ni evasión. HTTP 403/429 mantiene suspensión.

108 pruebas offline, dos nuevas: unión sin duplicados y retroceso tras 406. Instala solo los cinco módulos y la prueba; verifica ambas páginas y mismos datos, vuelve a iniciar el timer.
