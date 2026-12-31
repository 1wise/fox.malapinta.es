# Propuesta de integración para revisión

**Resultado actual de la simulación** · 2 referencias cotejadas, 0 incorporaciones, 0 etiquetas promovidas, 0 cambios en RAG o partidas. La [orden](../../in/2026-12-31-autocompletado-v1.6/ORDEN.md) reserva la decisión editorial y docente a Henri.

## Secuencia propuesta

1. Validar listas, archivos y huellas contra [insumos.json](insumos.json). Mantener independientes los commits de datos, del contrato y de cada entrega. Un cambio de corte requiere revisión explícita.
2. Comparar por `inputCommit + recordId + rowSha256`. Confirmar fuente, URL, idioma, licencia y procedencia con la fila. Conservar aparte el texto de orientación. Mantener los candidatos en su propio fichero, sin activar las 40 propuestas v1.4.
3. Para cada propuesta, conservar el esquema editorial v1 y enlazar un JSONL de evidencia mediante la misma identidad. Registrar fuente, etiqueta, campo, valor factual autorizado o referencia, motivo, URL, incertidumbre y estado. Mantener las huellas del autor separadas de las calculadas durante la auditoría.
4. Calcular SHA-256 sobre JSON UTF-8 canónico con claves ordenadas, separadores compactos y sin salto final. Conservar el orden de las listas. Para la caché comprobar el identificador, la huella de fila, las huellas de `tags` y `tagEvidence`, la del objeto que contiene ambos y la del fichero de derivación. Esta serialización es la propuesta de cotejo de Maria. Confirmarla con los autores antes de reutilizar. Un campo ausente produce `null` en la auditoría y bloquea la reutilización.
5. Con otro commit autorizado, volver a comprobar las referencias antes de asociar el nuevo corte. Ante cambios en reglas, etiquetas, pruebas de campo, mapa o intérprete, recalcular los resultados afectados. Regenerar el lote completo si no se puede acotar el cambio. Repetir un lote antes de extender la generación.
6. Emplear `compileMechanical` una vez por lote. Separar rutas, motivos primarios y lecturas relacionadas. Verificar los motivos en el material permitido. Requerir componente o condición explícita para hardware. Mantener las facetas para búsqueda y `countsAsGameplayEvidence=false`.
7. Revisar los temas RAG por disciplina. El esquema editorial usa `data`, `systems`, `monitor` y `penetration`. El árbol los asocia a `datos`, `sistemas`, `monitorizacion` y `analisis_riesgos`. El selector RAG usa `riesgos` para la última. Conservar v1 y habilitar la navegación v2 solo bajo selección expresa.
8. Preparar una capa independiente de referencias aprobadas, con decisión y procedencia por ficha. Construir la variante CC únicamente desde las fuentes permitidas en [su índice](cc/indice.json). Ante una retirada, excluir la referencia de esa capa. El procedimiento deja intactas las filas originales.

El orden de revisión propuesto empieza por las 180 lagunas fuera del delta. Sigue con las altas y modificaciones, con comprobación específica de la revisión AMD, y después con las demás filas. El histórico se cotejará por fuente y partición una vez resuelta la identidad. La edición CC reutiliza esas comprobaciones.

## Reproducción local

Se usaron Python 3.12, jsonschema 4.26, Node.js 24 y Git. El repositorio local debe disponer de los objetos fijados en [insumos.json](insumos.json), incluido el commit de Avatar de la rama independiente. El comando parte de la raíz del repositorio y requiere un directorio de salida nuevo.

```bash
dir_rev=Maria/out/2026-12-31-autocompletado-v1.6
dir_tmp=$(mktemp -d)
python3 "$dir_rev/auditar.py" --repo . --out "$dir_tmp/control" &&
  (cd "$dir_rev" && sha256sum -c MANIFEST.sha256) &&
  for arc in resultados.json fuentes.csv ramas.csv ramas-por-fuente.json pendientes.csv revision-amd.jsonl cc/indice.json
  do
    cmp "$dir_rev/$arc" "$dir_tmp/control/$arc" || exit 1
  done
```

El modo `--snapshots` admite las carpetas `data`, `contract` y `avatar` con sus rutas Git originales. La auditoría verificó los archivos del corte y repitió el cálculo tras extraer los árboles Git locales. Los siete resultados fueron idénticos byte a byte. Se comprobaron los árboles de datos, paquete activo y salida de Avatar frente a sus identificadores Git. Los tiempos variables de los ensayos se excluyen de las salidas.

La prueba RAG monta en un directorio temporal las dependencias de Cátedra fijadas por huella. Aísla los módulos de servicios externos que la ruta de Cátedra no utiliza. Las pruebas sintéticas solo verifican el intérprete. No se incorporan a las métricas de fichas. Los comandos no descargan datos, ejecutan instaladores ni publican contenido.
