# Cobertura del corte común

| Conjunto | Comprobación | Resultado |
| --- | --- | --- |
| Observatorio · 21:58:05 UTC | 30 archivos, 26 fuentes con filas y 1 habilitada sin filas | 19.814 identidades únicas y 19.814 huellas de fila válidas |
| Archivo · 22:05:49 UTC | 107 archivos, 105 lotes de registros, 74 particiones declaradas | 456.182 NVD y 11.306 Alpine. Ninguna clave nativa repetida |
| Edición CC | 57 archivos, incluidos 55 de registros | 13.331 recientes y 11.306 históricas Alpine, en proyecciones separadas |
| Contrato 1.6.0 | 18 archivos del paquete y cuatro componentes de la derivación | 140 etiquetas anteriores conservadas, 40 nuevas de hardware, 40 candidatas v1.4 inactivas |

Todas las horas corresponden al 31 de diciembre de 2026. Se verificaron las listas de archivos y sus SHA-256, la huella canónica de cada fila, los recuentos por fuente, las particiones y los dos enlaces de procedencia CC. Los totales de los corpus se mantienen separados. La proyección CC reutiliza los mismos objetos Git de sus orígenes.

## Trabajo editorial

| Grupo del Observatorio | Fichas | Interpretación |
| --- | ---: | --- |
| Altas | 2.377 | Incluyen las dos referencias AMD del piloto |
| Cambios | 4.482 | Cada elemento de la cola corresponde a su fila |
| Sin cambios según el delta | 12.955 | Incluyen las 180 sin enriquecimiento |
| Sin enriquecimiento | 180 | Intel 177 y openEuler 3. Ninguna en el delta |
| Fuera de los idiomas del esquema v1 | 32 | ALT Linux en ruso. Preservar `ru` |
| Propuestas localizadas | 2 | 2 de 6.859 en la cola. Las otras 6.857 carecen de propuesta localizada |

Los tres primeros grupos particionan el Observatorio. Los demás se solapan con ellos. La cola coincide fila por fila con las altas y los cambios declarados. Este control no reconstruye otra instantánea. El estado de enriquecimiento describe los metadatos de origen y es independiente del estado de revisión editorial.

[fuentes.csv](fuentes.csv) incluye todas las fuentes habilitadas, también `arm-security` con cero filas. Los idiomas son inglés en 19.733, francés en 49 y ruso en 32. [pendientes.csv](pendientes.csv) permite localizar cada excepción sin reproducir su contenido.

## Qué mide el mapa

El intérprete oficial se compiló para el lote. La comprobación del piloto se repitió con otra instancia antes del recorrido general. Se separaron tres medidas en [ramas.csv](ramas.csv) y [ramas-por-fuente.json](ramas-por-fuente.json). En la matriz dispersa se omiten las celdas de valor cero.

| Campo | Medida | Resultado |
| --- | --- | --- |
| `navigation` | Rutas de consulta que el intérprete devuelve por las etiquetas existentes | 156.377 pares ficha-rama, repartidos entre las 48 ramas |
| `direct` | Candidaturas directas con evidencia incluida en el corte | 0. Ninguna fila del Observatorio exporta motivos utilizables en `tagEvidence` |
| `titleCheck` | Control independiente con alias literales del título y etiquetas ya presentes | 69 fichas, 96 pares, 11 ramas. Indicios para revisión, sin promoción |

Las 19.814 fichas tienen varias rutas. Todas contienen `trazabilidad`, que por sí sola abre `registro-cambios`, `fuentes-contraste`, `integridad-copia` y `retencion-registros`. Esas cuatro ramas alcanzan el 100 % de navegación. Esta cifra no demuestra cobertura docente. Hay 47 fichas con al menos una de las 40 etiquetas de hardware nuevas. El editor o la marca por sí solos no justifican la asociación.

La comprobación de títulos es una prueba de sensibilidad independiente de Maria. Solo usa coincidencias léxicas del motor fijado y excluye motivos heredados del editor. Sus resultados agregados no se incorporan a las fichas ni sustituyen la evidencia de Avatar o Ei. La ausencia de etiqueta o coincidencia deja abierta la revisión de otros campos.

## Archivo y coincidencias

NVD cubre las particiones de 2002 a 2026 y Alpine desde v3.2. De las 74 particiones declaradas, 73 contienen filas y `v3.3.community` declara cero. El archivo aporta `source`, `partition`, `id` y `rowSha256`. Carece de `recordId`, `tags` y `tagEvidence`. Su cobertura por rama queda sin determinar. La matriz solo incluye el Observatorio.

Hay seis pares con URL común en el Observatorio y 2.576 URL exactas compartidas entre Observatorio y Archivo. Cada procedencia conserva sus derechos y su identidad. No hay coincidencias de URL del piloto AMD en el Archivo de este corte. Los recuentos describen referencias documentales y no permiten contar incidentes únicos.

## Árbol y RAG

Se verificaron 12 grupos, el índice inverso, 48 ramas, 67 conexiones, cuatro disciplinas y las anclas de hardware. Las 76 reglas anteriores se conservan. Pasaron las cuatro pruebas de taxonomía de hardware, las pruebas del intérprete, 100 comparaciones con la implementación original y 2.000 repeticiones sintéticas.

Las llamadas locales a `rag.pick` cubrieron 24 temas de Cátedra v1 y 48 de v2 con su perfil y huella de contexto. La consulta de hardware en v1 se rechazó como se esperaba. Las 24 ramas hardware de v2 conservan el ancla, los pasos vacíos y la ausencia de fichas Atlas propias. Se comprobó la generación de contexto con el preset `gemma` sin inferencia. Quedaron fuera de la prueba los servicios HTTP, las bases en vivo, los modelos y las partidas.
