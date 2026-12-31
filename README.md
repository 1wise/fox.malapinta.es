# Fox Malapinta · IT Breach Intelligence Guild
**OpenMinds / 1wise · rama estable de recuperación `main` · 31 diciembre 2026**

Una entrada para recuperar el conjunto completo del Guild y el observatorio FOX NOC. Las ramas de edición se conservan como registro histórico; no es preciso escoger entre ellas para recuperar el código estable.

## Estado verificado
| Componente | Código estable y recuperación |
|---|---|
| Guild nativo Camelot | Árbol consolidado G1.11–G1.16 (incluye catálogo Top144 y canales de mantenimiento). Fuentes `camelot/`, `src/`, `worker/`, `build.py`, `Avatar/`; ver [guía nativa](camelot/README.md) y [revisión](camelot/REVISION.md). |
| FOX Ask-Jeeves NOC | **0.2.30**, verificada en ambos dominios el 31/12/2026: 180 etiquetas activas, 48 ramas (24 fundamentos y 24 hardware), 67 conexiones, 144 itinerarios originales. 456.182 fichas NVD y 11.306 Alpine accesibles dentro de las fichas comunes (467.488 referencias); filtros y paginación histórica independientes, nuevas etiquetas en reindexación local progresiva. Dossiers vivos, RAG v1/v2, edición CC optativa, referencias CWE y gestores Fedora/Red Hat, Debian BTS y Alpine Aports bajo demanda con derechos diferenciados. [Paquete íntegro de código y plantillas](recovery/fox-noc-0.2.30-full.tar.gz), [SHA-256](recovery/fox-noc-0.2.30-full.sha256), 194 pruebas locales. [Entrega 0.2.30](Avatar/crawler/out/2026-12-31-noc-0.2.30-fichas-comunes/README.md) y [encargos Avatar/Ei](docs/formacion/encargos-2026-12-31-v1.6/). Las propuestas anteriores v1.4 siguen sin activar; no se incluyen cuerpos de fichas registrados. |
| Datos actualizados automáticamente | [Último observatorio en la rama de datos](https://github.com/1wise/fox.malapinta.es/tree/datos/fox-observatorio/feeds/fox-observatorio/current); [archivo histórico](https://github.com/1wise/fox.malapinta.es/tree/datos/fox-observatorio/feeds/fox-archivo/current) (primer corte publicado el 31 de diciembre). El recuperador verifica ambas y la edición optativa CC, cuando esté publicada, sin mezclar ramas. El último corte Git comprobado a las 19:18 CET todavía era anterior a la web; no confundir fecha y cobertura del corte publicado con el estado en vivo. |
| Contenidos y servicios | [Guild](https://fox.malapinta.es/) · [NOC](https://fox.ask-jeeves.pro/) · [Archivo histórico](https://fox.ask-jeeves.pro/noc-archivo.html) · [Árboles formativos](https://fox.ask-jeeves.pro/noc-formacion.html) · [Nube de etiquetas](https://fox.ask-jeeves.pro/noc-etiquetas.html) · [Referencias y tendencias](https://fox.ask-jeeves.pro/noc-referencia.html) · [Juego FOX T42](https://fox.t42.pro/) · [Labyrinth](https://labyrinth.t42.pro/) · [Contacto](https://t42.pro/contacto/). Los proyectos periféricos tienen sus propios repositorios y despliegues. |

## Cátedra FOX · mapa formativo
[Guía aprobada, edición 1](docs/formacion/README.md) · [Mindmap editable](docs/formacion/fox-catedra-plano-v1.mm) · [Plano JSON compacto para RAG](docs/formacion/fox-catedra-map-v1.json). Cuatro disciplinas en dos ejes complementarios, 24 ramas, 144 itinerarios y 288 referencias originales. El RAG v1 preserva las 24 ramas de fundamentos; el RAG v2 incorpora 24 ramas hardware. La edición activa no altera las pruebas ni las evidencias de una partida. [Nube y Mechanical Intelligence](https://fox.ask-jeeves.pro/noc-etiquetas.html).

[Navegador cardinal edición 2](docs/formacion/web/README.md) · [Guía completa con hardware](docs/formacion/web/public/guia.html) · [Plano JSON de 48 ramas](docs/formacion/web/public/mapa.json). Disponible en [Ask-Jeeves](https://fox.ask-jeeves.pro/catedra/) y [Malapinta](https://fox.malapinta.es/catedra/).

## Recuperación integral pública
En una estación de trabajo o servidor nuevo, sin alterar una instalación activa:
```bash
git clone --branch main --single-branch https://github.com/1wise/fox.malapinta.es.git
cd fox.malapinta.es
bash recovery/prepare.sh "$HOME/fox-restauracion"
```
El directorio nuevo contiene:
- `guild/`: árbol íntegro del Git en el commit elegido; incluye instrucciones, fuente, aportaciones de Avatar y entregas históricas.
- `noc/`: fuente completa 0.2.30, plantillas, catálogos y pruebas; SHA de cada archivo y [procedimiento de instalación limpia](recovery/RECUPERACION-NOC.md).
- `datos/feeds/`: último corte publicado realmente, con verificación SHA-256 por archivo; incluye la edición CC separada cuando exista; no mezcla ni suma los corpus.
- `REVISIONES.txt`: commits exactos de código y datos.

No ejecutar un instalador sobre producción que ya funciona. En un host limpio, consultar primero las instrucciones `noc/RECOVERY.md`; el instalador NOC inicia solo la API local, sin rastreo, secreto, Nginx ni interfaces públicas hasta restaurar configuración revisada. Para Guild, construir/preparar en un árbol vacío y probar de forma separada. No se afirma que una recuperación bare-metal haya sido ejecutada de principio a fin.

## Estado privado indispensable para una recuperación real
Git no contiene la base de cuentas, tokens, claves, configuraciones locales, permisos efectivos, cola de rastreo, SQLite original o material de derechos restringidos. Tampoco reconstruye esos estados a partir de las fichas públicas. En Camelot, crear una copia de seguridad privada como root:
```bash
sudo python3 recovery/backup-local.py
```
El script comprueba rutas efectivas de los procesos NOC y Guild, exige las tres bases SQLite, unidades del sistema, montajes persistentes detectados y unidades/configuración del publicador del usuario que ejecuta sudo, incluye las unidades de referencias y Bugzilla y copia la caché CWE/Bugzilla si está inicializada (registra su ausencia si aún no existe); el índice derivado se regenera. Guarda instantáneas SQLite coherentes mediante la API de copia de seguridad, código activo, configuración FOX y vhosts específicos. Aborta sin certificar si falta un miembro obligatorio. Las copias SQLite son coherentes individualmente; no son una transacción común ni acreditan un ensayo de restauración. Prueba aislada: `python3 recovery/test-backup-local.py`. Produce un archivo root-only con huella SHA-256 en `/srv/fox-recovery/`, incluidos los temporales. Aborta si `/srv` no está en un sistema de archivos separado de `/`: Camelot dispone de solo 60 GB en root. Mantener una copia cifrada y fuera de Camelot; no subirla a Git. Conservar o reemitir certificados TLS y claves de administración por separado. Para recuperación, abrir el archivo en una zona de staging, cotejar inventario, reponer las cuentas de servicio y dependencias y validar antes de sustituir nada. No restaurar sobre una base y conexiones activas.

## Almacenamiento Camelot
Partición de trabajo `/srv` separada de root. Montajes bind persistentes: `/srv/fox-storage/state` → `/var/lib/fox-ask-jeeves`, `/srv/fox-storage/git` → `/home/enki/fox-observatorio-data`, `/srv/t42-labyrinth` → `/opt/t42-labyrinth`. Restaurar montajes, equivalencias SELinux y dependencias de arranque antes de activar servicios. El recuperador público usa una zona temporal dentro del destino elegido; en Camelot elegir `/srv` para recuperaciones voluminosas.

## Disciplina de ramas
- **`main`: única referencia del código estable y restauración.** Las siguientes entregas estables se incorporan aquí con su paquete íntegro y pruebas. No hay que escoger versiones viejas ni aplicar una secuencia larga de parches.
- `datos/fox-observatorio`: rama generada, escritura únicamente del publicador documental. No se mezcla en main ni se hacen cambios editoriales allí. El recuperador baja su último commit; el código no depende de un corte antiguo.
- `edicion/fox-crawler-preliminar` y ramas G1.11–G1.16: historial de edición, mantenidas para reproducir entregas; no son la referencia de recuperación. Las dos historias de `main` y la rama de edición se preservan como padres de la consolidación, sin force push.
- La antigua rama main contenía dos ficheros preliminares (uno marcador, otro solo dos casos). Se conservan sus bytes como [material histórico](recovery/legacy-main/), no se presentan como un catálogo Top144 completo. Los catálogos vigentes se encuentran en el árbol del Guild y en la fuente NOC.
- [Documentación anterior G1.10](recovery/README-G1.10.md) conservada para contexto histórico.

CC BY 4.0 solo para aportaciones originales OpenMinds/1wise; las fuentes conservan su propia licencia, por ejemplo Alpine CC BY-SA. Los títulos CWE cotejados conservan sus términos originales y quedan fuera de Git CC. Los datos Debian masivos y las fichas de Debian BTS/Alpine Aports permanecen locales hasta confirmar derechos de publicación; no se incluyen textos protegidos, credenciales o perfiles en esta entrega. La distinción honorífica del juego no concede permisos del Guild.
