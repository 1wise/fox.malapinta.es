# FOX NOC 0.2.11 · ficha de contenido sin API

Se distingue referencia, ficha API estructurada y copia textual de lectura.

- **EFF y Let's Encrypt:** se aprovecha el texto ya incluido en el RSS (50 y 127 textos comprobados en las muestras, respectivamente); no se repite la descarga de la página si el RSS ya proporciona el texto.
- **CERT-EU** proporciona un resumen RSS, que se conserva y se complementa con lectura de la página original; también las recomendaciones CERT-FR sin API adicional y las referencias antiguas de EFF sin texto. Son adaptadores fijos, limitados a las rutas originales previamente verificadas.
- Antes de leer páginas originales, se consulta y cachea robots.txt durante 24 horas, se verifica la ruta y se respeta el mayor de los intervalos aplicables. Cada lectura comparte la pausa de 11 minutos del proveedor, incluida la API de CERT-FR. No se siguen enlaces, imágenes, PDFs, scripts o páginas fuera de la lista. Ante 403/429 se pausa el proveedor. Presupuesto máximo por respuesta HTML: 2 MiB; texto privado hasta 64.000 caracteres. Sin modelos ni consultas adicionales para textos completos disponibles en RSS.
- Cada ficha tiene método de adquisición (RSS resumen/texto o artículo HTML), fecha, tamaño, hash del contenido de origen y del texto, etiquetas automáticas y enlace original. La copia textual se conserva sólo en SQLite privado para lectura y cotejo. Se excluyen bloques de cita, terceros embebidos y elementos activos. En ambas webs y en el RAG se publica una proyección prudente: referencia, etiquetas y extracto de hasta 25 palabras sólo para fuentes con una política general de reutilización documentada. No se publica el cuerpo completo ni se envía a modelos externos. Para Let's Encrypt, la licencia general del contenido no se presupone y no hay extracto público. El derecho a leer no concede una licencia sobre cualquier material de terceros.
- CERT-EU, EFF y CERT-FR: [licencia CERT-EU](https://cert.europa.eu/legal-notice), [licencia EFF](https://www.eff.org/copyright), [licencia CERT-FR](https://cert.cyber.gouv.fr/mentions-legales/). Las políticas de robots se consultan en tiempo de ejecución. No se activa el rastreo de los portales de fabricantes, ni de CCN/ANC sin sus respectivos permisos; Intel dispone de índice estructurado CSAF y NVD/CISA de API/dataset.
- Los conteos separan fichas API de fichas de contenido, y la última lectura documental se muestra en JSON. Los documentos se enriquecen progresivamente; los RSS se actualizan a su turno normal, no se reobtienen antes de tiempo. Se conserva el histórico, la ventana y las fuentes configuradas.

## Activación sobre 0.2.10
`sudo bash apply.sh`. Valida la base y las pruebas, crea nuevas tablas privadas sin alterar las existentes, añade contenido documental a la vista pública y reinicia el timer. No cambia las credenciales, los modelos, las fuentes activadas ni sus límites.

Lectura privada por el operador (sin consulta remota):
```bash
cd /opt/fox-ask-jeeves/0.2.0
sudo .venv/bin/python -m fox_crawler.documents --source eff --url 'URL_ORIGINAL_EXACTA'
```

Aportaciones propias CC BY 4.0; los derechos de cada pieza externa permanecen con sus titulares.
