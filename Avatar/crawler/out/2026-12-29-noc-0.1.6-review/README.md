# FOX · Ask-Jeeves NOC — 0.1.6 revisión

Edición pública de trabajo de Fox Malapinta / OpenMinds · 1wise, 29 de diciembre de 2026. Preoperativa, sin ejecución real, sin aval institucional. Contiene el generador de las vistas NOC (31 fuentes, mandos, informe documental, nube de etiquetas, directorio de suscripciones y cuatro disciplinas), registro XML v0.4, taxonomía ampliable, colector de metadatos delimitado 0.1.1, API de estado y pruebas de ficción. El prototipo PHP/Twig de 0.1.1 se conserva en `integration/php` como referencia independiente, no integrado todavía con esta vista. No es un paquete de instalación ni una actualización del servicio. El entorno y los secretos de producción no forman parte de la entrega.

## Revisar sin Internet

Requisitos para revisar: Python 3.12+ estándar. Los archivos de salida se generan localmente. No es necesario instalar nada, ejecutar el colector real, usar privilegios, consultar fuentes ni modificar el servidor.

```sh
python3 build.py
python3 simulate.py
```

Abrir `dist/index.html`, `dist/informe.html`, `dist/tags.html` o `dist/terminal.html` localmente. El informe es un registro preoperativo, no una recogida real. `dist/informe.json` identifica expresamente los datos operativos no observados. Los enlaces externos son referencias, no invitaciones a rastrear. Los mandos describen operaciones, no las ejecutan desde la web. La carpeta `data/config.json` tiene cero fuentes habilitadas por defecto. Las simulaciones utilizan respuestas ficticias y bloquean el acceso de red de Python. No ejecutar pruebas de tráfico contra terceros.

## Revisión

Leer `AVATAR.md`, `SALVAGUARDAS.md` y `LICENCIA.md`. Mantener separados los resultados de simulación, las observaciones documentales y las propuestas. Los datos originales se mantienen versionados. El resultado de Avatar se entrega como informe independiente, no como cambio directo en producción.

Esta edición incorpora los dos candidatos de Avatar, sin activar fuentes, y el registro de recepción voluntaria por correo/RSS. Ver `data/suscripciones.json`: las lagunas son explícitas; los canales no son permisos y no se han realizado suscripciones.

El informe incorpora los dos catálogos conceptuales de Avatar (144 + 144), conserva los archivos originales y su procedencia. Las prioridades son editoriales y no corresponden a eventos observados.

288 fichas detalladas, 46 plantillas editoriales originales, etiquetas compartidas entre el Atlas y el directorio con recuentos separados. Parámetros hipotéticos y criterios de cierre, nunca una alerta observada.

Cobertura regenerable (aportación Avatar contrastada): `python3 cobertura.py --fuentes data/fuentes.xml --out cobertura.json`. Se documenta SHA-256 y se distinguen elementos de canal, acceso/formatos documentados y derechos. Campos de procedencia normalizados en fichas.
