# FOX NOC 0.2.3 · Biblioteca de editores, Capítulo IV y PostQuantum

60 secciones de editores/proyectos, 54 canales (incluidos candidatos, archivos y foros, no todos suscribibles), 38 vías documentadas de alta o recepción y 19 referencias públicas iniciales, 10 etiquetadas **PostQuantum**. Se integran las 31 fuentes base, las propuestas de gobernanza/mantenimiento y el registro de canales de Avatar, respetando estados pendientes y procedencia. La biblioteca es independiente del Atlas y del observatorio automático.

Se muestran títulos, metadatos bibliográficos, URLs oficiales, notas propias y condiciones por referencia. No son copias de boletines recibidos por correo, expedientes privados, ni alertas locales. CCN requiere autorización escrita para reproducción/adaptación; la consulta apunta al editor. Los documentos oficiales ONU y los boletines informativos propios tienen reglas específicas de dominio público y excepciones; informes editoriales y material de terceros se revisan individualmente. No se descarga contenido ni se habilitan fuentes por este parche.

## Activación en Camelot

`sudo bash apply.sh` sobre producción 0.2.2 original o con la entrega oficial de contacto ya aplicada. Conserva estado SQLite, mandos, fuentes activadas, configuraciones, timer y cadencia de enriquecimiento. Incluye la misma integración del formulario T42 y Git. Valida hashes, pruebas en copia, respaldo y rollback. La biblioteca está en `/biblioteca.html`, las referencias JSON en `/biblioteca.json`, PostQuantum en `/biblioteca-postquantum.html`, el capítulo IV ampliado en `/suscripciones.html#biblioteca-canales`.

## Incorporación editorial posterior

Para registrar documentos adicionales, usar sólo metadatos revisados y públicos; no incluir cabeceras personales, URLs de seguimiento/suscripción individual ni copias de mensajes protegidos. Ejemplo de manifiesto (sustituir campos ficticios por los reales y comprobar antes de autorizar):

```json
{"approved_public":true,"publisherId":"ccn-cert","document":{"id":"referencia-unica","title":"Título del documento","date":"2026-12-30","kind":"boletín","url":"https://www.ccn-cert.cni.es/","tags":["PostQuantum"],"rights":"Sólo enlace; permiso pendiente","rightsEvidence":"https://www.ccn-cert.cni.es/es/aviso-legal.html","note":"Nota editorial propia y no sensible.","mode":"reference-only"}}
```

```bash
sudo /opt/fox-ask-jeeves/0.2.0/.venv/bin/python /opt/fox-ask-jeeves/0.2.0/library_import.py /ruta/manifest.json
sudo restorecon /opt/fox-ask-jeeves/0.2.0/dist/biblioteca.json
```

La herramienta rechaza duplicados y tipos/URLs/etiquetas inválidos, no consulta red y actualiza el JSON atómicamente. Las páginas lo leen al instante. Para preparar otra edición determinista de la semilla, `python3 build_seed.py /ruta/a/data-de-0.2.0`. Referencias a revisiones anteriores en `prior-references.json`.

Aportaciones originales 1wise / OpenMinds y Avatar con atribución, CC BY 4.0 dentro del alcance de los derechos de sus autores. No se relicencian materiales ni publicaciones ajenas.
