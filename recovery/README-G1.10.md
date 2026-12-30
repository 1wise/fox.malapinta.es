# Fox Malapinta · IT Breach Intelligence Guild

**Edición G1.10 · 26 de diciembre de 2026**

El Guild es una institución independiente dedicada al análisis defensivo. La distinción honorífica del juego es independiente de los permisos del Guild. La distribución incluye el servidor de cuentas, el esquema vacío de la base de datos y los materiales educativos. Los proyectos externos conservan su propia distribución.

[Sitio público](https://fox-malapinta-guild.workspace-441958.chatgpt.site/) · [Descargas](https://fox-malapinta-guild.workspace-441958.chatgpt.site/descargas/) · [Academia del Guild](https://fox-malapinta-guild.workspace-441958.chatgpt.site/academia/)

## Colecciones de la G1.10

- [Alertas educativas](https://fox-malapinta-guild.workspace-441958.chatgpt.site/alertas/) reúne 20 ejercicios ficticios de observación y respuesta. La prioridad editorial marca el orden de estudio. Se puede contrastar el hecho con la pregunta antes de desplegar la medida defensiva.
- [Mantenimiento Linux](https://fox-malapinta-guild.workspace-441958.chatgpt.site/mantenimiento/) propone 20 prácticas. Los estados, factores de sucesión y planes se refieren a equipos simulados. Hay enlaces al taller para las piezas compartidas. Se mantienen las cinco fichas originales y su conexión con la trayectoria. Una nota independiente sobre OpenWeather distingue la [convocatoria de Fedora de 2025](https://www.mail-archive.com/devel-announce%40lists.fedoraproject.org/msg03498.html) para el [paquete](https://packages.fedoraproject.org/pkgs/gnome-shell-extension-openweather/gnome-shell-extension-openweather/) del mantenimiento de la [extensión de GNOME](https://extensions.gnome.org/extension/750/openweather/).
- [Observatorio Avatar](https://fox-malapinta-guild.workspace-441958.chatgpt.site/avatar/) muestra solo casos de fuentes CC BY 4.0 aprobados. El ejemplo se abre en local. La publicación, los permisos y la revisión siguen requiriendo la sede en línea.

Las dos colecciones de prácticas permiten buscar por texto, filtrar, marcar fichas estudiadas y descargar los JSON de cada ficha o colección. Las marcas permanecen en el navegador. La interfaz está disponible en cuatro idiomas y estas 40 fichas conservan su texto original en castellano.

`src/colecciones.js` utiliza los ficheros `src/datos/top20-alertas-criticas.json` y `src/datos/top20-linux-mantenimiento.json`. La compilación incorpora ambos a la web, el manifiesto, la edición autónoma y el ZIP. Son conjuntos de ejercicios con formato propio. El catálogo DEMO clásico conserva sus tres casos y el contrato de entrega semanal sigue siendo `fox-guild.avatar.v1`.

## Observatorio Avatar

**[Avatar · Preparar el primer lote y las entregas semanales](Avatar/README.md)** · [Operador · Registrar la huella y activar el envío](Avatar/OPERACION.md)

El [canal del Guild](https://fox-malapinta-guild.workspace-441958.chatgpt.site/avatar/) admite lotes periódicos `fox-guild.avatar.v1` con material CC BY 4.0. La muestra sobre recuperación de copias se inspira en la guía del Australian Signals Directorate citada en `src/avatar/ejemplo.json`. La muestra se abre localmente y no forma parte del tablón publicado.

El [kit de Linux](https://fox-malapinta-guild.workspace-441958.chatgpt.site/avatar/kit.zip) incluye el [procedimiento de configuración](src/avatar/README.md), el esquema, el cliente y la muestra. La distribución completa también contiene el kit en `public/avatar/kit.zip`. El remitente genera su clave en el equipo emisor. El titular del Guild registra la huella. La base de datos guarda la huella y los lotes, incluidos los rechazados y retirados. No enviar información privada. Cada lote pasa por revisión de la administración antes de aparecer en el Tablón. La vista autónoma incluye el validador y la muestra, sin cuentas ni acceso a la cola.

## Portada del Guild

El tablón muestra los expedientes de práctica de la colección activa, ordenados por fecha. Al elegir uno, la Mesa del analista presenta su resumen, la fuente y lo que queda por comprobar. Desde ahí se puede descargar la ficha o abrir el cuaderno para trabajar con las pruebas.

La tercera columna reúne accesos a fuentes de Andorra, España, Francia y Canadá, al resto de la Biblioteca y a las prácticas de la Academia. Los enlaces institucionales se abren a petición del lector. El tablón y la Mesa funcionan también sin conexión.

## Mantenimiento crítico de Linux

La [mesa de mantenimiento](https://fox-malapinta-guild.workspace-441958.chatgpt.site/linux/) reúne cinco prácticas de relevo. XZ Utils y liblzma cubren la compresión, el núcleo de Linux cubre los controladores, glibc cubre la resolución de nombres, systemd cubre el arranque y OpenSSH Portable cubre el acceso autorizado al laboratorio.

1. Elegir el componente. Anotar paquete, procedencia y versión, equipo responsable y relevo, prueba repetible y plan de recuperación. Usar datos ficticios.
2. Cada ficha se guarda en el navegador. El contador indica cuántos campos tienen texto. El Guild no inspecciona máquinas ni instala actualizaciones. **Descargar JSON** genera una ficha de práctica `fox-guild.linux.v1`.
3. Para colaborar, consultar las normas del proyecto y las [peticiones de ayuda de Debian](https://www.debian.org/devel/wnpp/). Si existe una aportación real, la opción **Registrar una aportación real** abre una entrada curricular con el componente, el nombre y el repositorio de referencia. Las respuestas de laboratorio se conservan por separado.

La columna de fuentes distingue el [incidente de XZ de 2024](https://tukaani.org/xz-backdoor/), el apoyo de [Sovereign Tech Fellowship](https://www.sovereign.tech/programs/fellowship) y la gestión de actualizaciones de equipos Linux descrita por la [Gendarmería francesa](https://www.gendarmerie.interieur.gouv.fr/crgn/content/download/27357/file/Revue%20N%C2%B0263.pdf?inLanguage=fre-FR&version=10#page=26). Los enlaces se abren a petición del lector.

## Ficha curricular de los jugadores

Desde [Ficha curricular](https://fox-malapinta-guild.workspace-441958.chatgpt.site/trayectoria/) o **Mi cuenta**, elegir **Añadir proyecto**. Registrar el repositorio original, la participación, la especialidad, las fechas y el trabajo realizado. Se puede añadir el fork propio, indicar su propósito y relacionar la entrada con un componente de Linux. El registro admite proyectos de otros ámbitos. Los repositorios y forks distintos se cuentan por separado aunque existan varias aportaciones al mismo proyecto.

- **Declarada** recoge la descripción de la persona participante. **Documentada** indica que se han añadido enlaces a evidencias, hasta cinco por entrada. Las URL se introducen manualmente, sin acceso a cuentas de Git. Solo se admiten enlaces HTTPS públicos de GitHub, GitLab.com, Codeberg, Salsa, Sourceware o git.kernel.org sin credenciales ni parámetros. La revisión del contenido de los enlaces es humana.
- **En este navegador** funciona sin cuenta y en el HTML autónomo. Cualquier persona que utilice ese perfil de navegador podrá consultar la copia local. Exportar antes de borrar datos. En caso de falta de espacio se avisará en pantalla.
- **En mi cuenta** requiere un perfil activo. La ficha admite 60 entradas privadas. **Copiar a mi cuenta** transfiere únicamente la entrada elegida. Las copias locales y las de la cuenta son independientes.
- **Solicitar validación** comparte temporalmente esa entrada y el alias con la administración. Se puede retirar la solicitud. En **Revisión del Guild**, otra persona de administración contrasta las evidencias y aprueba o devuelve la aportación. Los cambios posteriores anulan la validación. El reconocimiento del Guild se limita a la entrada revisada. El proyecto original conserva la decisión sobre cualquier integración o permiso.
- **Descargar JSON** genera `fox-guild.cv.v1` con la trayectoria de la pestaña activa, sus fechas y sus estados. Es una copia personal editable. La referencia de validación se conserva en la cuenta. La baja del perfil elimina sus entradas del servidor y conserva las copias locales.

## Libros de la saga

En [Libros](https://fox-malapinta-guild.workspace-441958.chatgpt.site/libros/) cada partida puede aportar una o varias ediciones. El depósito es voluntario y no cambia los permisos ni la distinción honorífica.

1. Elegir **Añadir libro**. Abrir el JSON de Fox con texto o capítulos, un HTML narrativo de Fox, un TXT o un Markdown de Mama Office. También se puede pegar un relato. El archivo se lee en el dispositivo y admite hasta 8 MB.
2. Revisar el título y la narración, retirar nombres, claves y notas privadas y elegir el idioma y la fase. Están disponibles **I · Origen**, **II · Tríada Excalibur**, **III · Escape de Alpine** y **Otras fases**. El límite del relato es de 200 000 bytes en UTF-8.
3. **Guardar en el navegador** permite leer sin cuenta. La copia local permanece en ese navegador y puede verla cualquier persona que use el mismo perfil del navegador. Descargar una copia antes de cambiar de dispositivo o borrar datos. La edición autónoma requiere almacenamiento local para conservar libros.
4. Con un perfil activo, abrir el libro en **En este navegador** y elegir **Depositar copia privada**, o depositarlo directamente desde el formulario. El servidor recibe solo el título, la fase, el idioma y el texto revisado. Admite 60 ediciones por perfil. La cuenta y el navegador conservan colecciones independientes.
5. En **Mis depósitos**, abrir una edición propia o autorizada y elegir **Proponer al Guild**. El titular o un administrador distinto del autor puede aprobarla o devolverla en **Revisión**. Tras la aprobación, los miembros activos pueden leerla y descargarla en **Colección del Guild**. El catálogo omite los alias. El autor puede retirar la propuesta o publicación y conservar el depósito privado. Las copias ya descargadas seguirán existiendo.

Cada colección agrupa las ediciones de un autor por título, fase e idioma. **Nueva edición** conserva las anteriores y avisa si el texto ya existe. Para separar dos aventuras del mismo tomo, asignarles títulos distintos. El JSON de lectura `fox-guild.book.v1` conserva `bookTitle`, `bookFullText`, `fase` e `idioma`. El TXT sirve para leer fuera del Guild. Para continuar una partida hace falta conservar el archivo original del juego.

## Repositorio y base formativa

La rama `main` de [1wise/fox.malapinta.es](https://github.com/1wise/fox.malapinta.es) contiene el código del Guild. Las descargas se encuentran en el pie de todas las páginas. El archivo HTML se puede abrir sin red. Para trabajar con el código fuente desde una copia de Git, usar Python 3.10 o posterior.

```sh
git clone https://github.com/1wise/fox.malapinta.es.git
cd fox.malapinta.es
python3 build.py
```

El resultado autónomo está en `public/guild-offline.html`. Las pruebas del servidor de cuentas y las instrucciones para desplegarlo se detallan más abajo. El archivo de configuración de ejemplo contiene un identificador de sustitución. Cada instalación debe usar su propio proyecto, su propia base de datos y sus propios secretos. No guardar credenciales, perfiles ni la configuración de producción en Git.

La Academia ofrece tres casos de análisis y una práctica de mantenimiento Linux. Completan la base formativa [OpenMinds · 1wise](https://www.alawise.es/1-s), [Fox y Mama Office](https://github.com/1wise/fox.t42.pro) y [Laberinto](https://github.com/1wise/labyrinth.t42.pro). Los dos últimos mantienen repositorios y ciclos de publicación propios.

## Abrir sin red

Tras compilar, o al utilizar la distribución que ya incluye la carpeta pública, abrir `public/guild-offline.html` directamente en el navegador con JavaScript habilitado. Incluye los tres expedientes DEMO, las 40 fichas de práctica, el cuaderno, los esquemas, las fuentes tipográficas y las imágenes. Los enlaces a instituciones externas requieren conexión. El archivo funciona con navegación por fragmentos y sin peticiones de datos. En entornos que bloquean el almacenamiento local, los cambios duran hasta cerrar la pestaña.

## Mi cuenta y gestión de usuarios

La web de [Fox Malapinta](https://fox-malapinta-guild.workspace-441958.chatgpt.site/cuenta/) permite entrar con ChatGPT. La lectura, los ejercicios y el cuaderno siguen abiertos. La edición sin conexión enlaza con la cuenta en línea desde Comunidad. El archivo autónomo no almacena una copia del padrón.

1. Al entrar por primera vez con la cuenta propietaria, elegir **Activar administración**. El servidor comprueba la identidad proporcionada por Sites. Solo se puede crear un perfil titular. La primera solicitud ordinaria nunca obtiene privilegios.
2. Cada aspirante elige un alias, acepta la carta de convivencia y envía la solicitud. La ficha permite comprobar su estado, modificar el alias y descargar una copia. La baja elimina el perfil del Guild, sus entradas curriculares y todas sus ediciones depositadas, incluidas las compartidas. La cuenta de ChatGPT y el cuaderno del navegador se conservan. Las cuentas suspendidas requieren intervención administrativa para la baja o la reactivación.
3. En **Mi cuenta → Gestión de usuarios**, seleccionar las solicitudes pendientes y abrir **Gestionar** en la ficha correspondiente. La aprobación asigna la función de aprendiz. Se puede denegar, reabrir, cambiar la función, conceder o retirar la distinción, suspender, reactivar o eliminar una ficha. La suspensión conserva los datos del perfil y retira los permisos mientras dure.
4. La titularidad queda protegida. Solo el titular puede nombrar administradores o modificar a otros administradores. Los perfiles de aprendiz, analista y revisor describen la actividad educativa y comparten el acceso público. La distinción honorífica es independiente de la función. Ningún rol importa o publica documentación de terceros.
5. El **Registro de cambios** conserva la fecha, la operación, las referencias internas del autor y del perfil afectado y la nueva función cuando corresponda. Los alias se consultan en las fichas existentes. Una baja deja referencias sin alias en el registro.

El servicio usa el identificador estable de Sites. El correo verificado se compara en el servidor con el secreto de titularidad. La base del Guild no almacena el correo, el nombre real, las contraseñas, las conclusiones ni los archivos originales del juego. El texto depositado se almacena en la base de datos del Guild. Los cambios exigen una sesión y una revisión vigente del registro. Solo el titular del perfil y la administración pueden consultar la ficha. La afiliación es independiente de los permisos para editar el sitio en Sites.

## Editar y reconstruir

Requisitos de desarrollo para la distribución completa — Python 3.10 o posterior, Node 24 y npm. Para la edición autónoma basta Python. Las pruebas de perfiles utilizan una base SQLite efímera con identidades ficticias.

```sh
python3 build.py
node test.mjs
node test-guild.mjs
node test-libros.mjs
node test-oficio.mjs
node test-avatar.mjs
node test-colecciones.mjs
GUILD_EXPORT=../salida python3 build.py
```

El generador reemplaza la carpeta derivada `public/` y actualiza `worker/shell.mjs`. El ZIP incluye las fuentes y las pruebas. El archivo `public/guild-offline.html` funciona directamente. El servicio de cuentas requiere la aplicación alojada.

Para una instalación nueva en Sites, usar el identificador del proyecto de destino en `.openai/hosting.json` a partir de `hosting.example.json`. Conservar el enlace `d1` con valor `DB`. Configurar `GUILD_OWNER_EMAIL` como secreto de producción con el correo de la cuenta titular antes de abrir las solicitudes. Las migraciones aditivas son `drizzle/0001_guild.sql` para las cuentas, `drizzle/0002_libros.sql` para los libros, `drizzle/0003_proyectos.sql` para las entradas curriculares y `drizzle/0004_avatar.sql` para la recepción de casos. El ZIP no contiene secretos ni datos de miembros. En el proyecto configurado, instalar con `npm ci`, regenerar con `python3 build.py` y compilar con `npm run build`. Publicar mediante Sites para aplicar las migraciones. Los cambios de titularidad requieren revisar el secreto y la identidad vinculada en la base.

El servidor depende de la identidad verificada por la pasarela de Sites. No exponer el servidor de desarrollo o el Worker de forma que un visitante pueda definir las cabeceras de identidad. Un servidor estático por sí solo carece de este servicio.

- `src/oficio.js` gestiona las prácticas de Linux. `src/curriculum.js` y `worker/proyectos.mjs` gestionan el historial curricular y comparten las reglas de `src/ficha.js`.
- `src/libros.js` importa, valida, muestra y exporta las ediciones. `worker/libros.mjs` controla el depósito privado y la revisión.
- `src/cuentas.js` implementa la ficha, las solicitudes, la administración y el registro. `worker/guild.mjs` valida permisos, transiciones de estado y revisiones en el servidor.
- `src/index.html` contiene la plantilla. `src/style.css` define la composición y la adaptación móvil. `src/app.js` gestiona vistas, idiomas y cuaderno.
- `src/control.js` valida los documentos locales y calcula el número de menciones y orígenes. Su validador está acotado a este perfil concreto.
- `src/i18n/` contiene la interfaz y los textos institucionales por idioma. Para añadir un idioma, registrar su etiqueta en `build.py` y `src/app.js` y conservar las mismas claves.
- `src/datos/catalogo.json` es la edición original en castellano. `ca.json`, `fr.json` y `en.json` contienen traducciones asistidas pendientes de revisión editorial. Cada una referencia el identificador y revisión originales. Una revisión desactualizada o un texto local modificado vuelve al castellano.
- `src/esquemas/` describe el perfil DEMO provisional de `fox-guild.alert.v1`. Los códigos, fuentes y fechas de los tres escenarios están fijados para el ejercicio. Una nueva identidad requiere actualizar el perfil y revisar su procedencia. La prioridad educativa se mantiene separada de la severidad técnica, que carece de evaluación.
- `src/datos/fuentes.json` contiene enlaces de consulta. Las instituciones no patrocinan el proyecto. Esta distribución no incorpora sus documentos.

## Fuentes de Francia y Canadá

La edición G1.2 añade el francés a la interfaz, la carta y los tres expedientes. El selector conserva el idioma predeterminado y la selección previa. En las referencias bilingües se muestra primero el idioma elegido, si está disponible.

En Francia, el CERT-FR de la ANSSI (FR-CERT) publica alertas de seguridad y avisos técnicos. La Biblioteca distingue ambas categorías. La Direction générale de la sécurité extérieure (FR-DGSE) figura por su función institucional de inteligencia exterior.

En Canadá, la Biblioteca agrupa las versiones oficiales inglesa y francesa de cada organismo bajo una identidad editorial del Guild. El Cyber Centre (CA-CYBER) ofrece alertas y avisos. El Digital Services Group (CA-DSG), también denominado Groupe des services numériques, sirve de referencia institucional para la transformación digital de Defensa. Los códigos son internos del catálogo de fuentes y distintos de los identificadores de expedientes.

Los enlaces solo se abren a petición del lector. No se descargan avisos en segundo plano. Las ediciones lingüísticas de un mismo boletín se cotejan mediante código y revisión y se consideran un único origen. Esta edición mantiene intactos los tres ejercicios.

## Intercambiar una práctica

Desde el Tablón se descarga la ficha original en castellano. Biblioteca exporta el catálogo activo y acepta un archivo JSON UTF-8 de hasta 128 000 bytes. Se puede editar la exposición de uno de los tres casos, incrementar su revisión y volver a cargarlo. Una ficha actualiza su caso. Un catálogo válido sustituye la selección de casos. Biblioteca permite restaurar la edición inicial. Todo archivo se comprueba antes de aplicar cambios. La sincronización y la gestión de retiradas entre instancias quedan pendientes.

La Mesa permite añadir o retirar la medición LAB-OBS-D en ECHO-DEMO-01. Hay dos menciones del mismo parte. Una medición propia añade un segundo origen. La exportación de una conclusión conserva el identificador, la revisión y el estado de la medición. La importación de una conclusión requiere que el caso y la revisión existan en la colección activa.

El cuaderno guarda un borrador y hasta diez versiones por caso y revisión en el navegador. El historial no viaja con el catálogo. Para cambiar de navegador u origen, exportar el catálogo y las conclusiones elegidas, después importar primero el catálogo. Para borrar los datos locales, borrar los datos del sitio en el navegador. Usar exclusivamente ejemplos ficticios.

## Comprobar la edición

`manifiesto.json` contiene SHA-256 de todos los archivos públicos salvo el propio manifiesto. Dentro del HTML autónomo el manifiesto se limita a los tres documentos JSON originales que pueden descargarse desde Federación. Ninguno está firmado. Los valores permiten cotejar copias y la veracidad del contenido exige una revisión independiente.

`node test.mjs` cubre la ida y vuelta de los JSON, entradas dañadas, duplicados, límites, filtros, notas, procedencia, hashes y la portada del Guild en los cuatro idiomas. Comprueba quince vistas autónomas y dieciséis vistas de la aplicación web sin peticiones externas. `node test-oficio.mjs` prueba los enlaces, las fechas, el aislamiento de fichas, los permisos de revisión, las exportaciones y las bajas. `node test-libros.mjs` comprueba la importación, la separación de perfiles, los duplicados, los límites, la revisión por otra persona y la retirada de ediciones con cuentas ficticias. Para la revisión visual, comprobar la navegación con teclado, cambiar el idioma con filtros activos y volver a abrir la edición autónoma.

## Créditos

Sello original de Fox Malapinta procedente de Malapinta 1.1.0. Favicon vectorial simplificado del zorro. Los grabados del valle y del libro se crearon para el proyecto mediante generación asistida. La interfaz utiliza DM Sans local. Las fuentes del proyecto conservan Newsreader y las licencias SIL Open Font License en `src/fonts/`. Los contenidos DEMO se han preparado para uso educativo local.

Autoría y créditos · https://www.alawise.es/1-s
