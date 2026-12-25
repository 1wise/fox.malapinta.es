# Fox Malapinta · IT Breach Intelligence Guild

**Edición G1.4 · 25 de diciembre de 2026**

El Guild es una institución independiente dedicada al análisis defensivo. La distinción honorífica del juego es independiente de los permisos del Guild. La distribución incluye el servidor de cuentas, el esquema vacío de la base de datos y los materiales educativos. Los proyectos externos conservan su propia distribución.

[Sitio público](https://fox-malapinta-guild.workspace-441958.chatgpt.site/) · [Descargas](https://fox-malapinta-guild.workspace-441958.chatgpt.site/descargas/) · [Academia del Guild](https://fox-malapinta-guild.workspace-441958.chatgpt.site/academia/)

## Repositorio y base formativa

La rama `main` de [1wise/fox.malapinta.es](https://github.com/1wise/fox.malapinta.es) contiene el código del Guild. Las descargas se encuentran en el pie de todas las páginas. El archivo HTML se puede abrir sin red. Para trabajar con el código fuente desde una copia de Git, usar Python 3.10 o posterior.

```sh
git clone https://github.com/1wise/fox.malapinta.es.git
cd fox.malapinta.es
python3 build.py
```

El resultado autónomo está en `public/guild-offline.html`. Las pruebas del servidor de cuentas y las instrucciones para desplegarlo se detallan más abajo. El archivo de configuración de ejemplo contiene un identificador de sustitución. Cada instalación debe usar su propio proyecto, su propia base de datos y sus propios secretos. No guardar credenciales, perfiles ni la configuración de producción en Git.

La Academia ofrece tres prácticas para observar, contrastar y comprobar. Completan la base formativa [OpenMinds · 1wise](https://www.alawise.es/1-s), [Fox y Mama Office](https://github.com/1wise/fox.t42.pro) y [Laberinto](https://github.com/1wise/labyrinth.t42.pro). Los dos últimos mantienen repositorios y ciclos de publicación propios.

## Abrir sin red

Tras compilar, o al utilizar la distribución que ya incluye la carpeta pública, abrir `public/guild-offline.html` directamente en el navegador con JavaScript habilitado. Incluye los tres expedientes DEMO, el cuaderno, los esquemas, las fuentes tipográficas y las imágenes. Los enlaces a instituciones externas requieren conexión. El archivo funciona con navegación por fragmentos y sin peticiones de datos. En entornos que bloquean el almacenamiento local, los cambios duran hasta cerrar la pestaña.

## Mi cuenta y gestión de usuarios

La web de [Fox Malapinta](https://fox-malapinta-guild.workspace-441958.chatgpt.site/cuenta/) permite entrar con ChatGPT. La lectura, los ejercicios y el cuaderno siguen abiertos. La edición sin conexión enlaza con la cuenta en línea desde Comunidad. El archivo autónomo no almacena una copia del padrón.

1. Al entrar por primera vez con la cuenta propietaria, elegir **Activar administración**. El servidor comprueba la identidad proporcionada por Sites. Solo se puede crear un perfil titular. La primera solicitud ordinaria nunca obtiene privilegios.
2. Cada aspirante elige un alias, acepta la carta de convivencia y envía la solicitud. La ficha permite comprobar su estado, modificar el alias y descargar una copia. La baja elimina el perfil del Guild. La cuenta de ChatGPT y el cuaderno del navegador se conservan. Las cuentas suspendidas requieren intervención administrativa para la baja o la reactivación.
3. En **Mi cuenta → Gestión de usuarios**, seleccionar las solicitudes pendientes y abrir **Gestionar** en la ficha correspondiente. La aprobación asigna la función de aprendiz. Se puede denegar, reabrir, cambiar la función, conceder o retirar la distinción, suspender, reactivar o eliminar una ficha. La suspensión conserva los datos del perfil y retira los permisos mientras dure.
4. La titularidad queda protegida. Solo el titular puede nombrar administradores o modificar a otros administradores. Los perfiles de aprendiz, analista y revisor describen la actividad educativa y comparten el acceso público. La distinción honorífica es independiente de la función. Ningún rol importa o publica documentación de terceros.
5. El **Registro de cambios** conserva la fecha, la operación, las referencias internas del autor y del perfil afectado y la nueva función cuando corresponda. Los alias se consultan en las fichas existentes. Una baja deja referencias sin alias en el registro.

El servicio usa el identificador estable de Sites. El correo verificado se compara en el servidor con el secreto de titularidad. La base del Guild no almacena el correo, el nombre real, las contraseñas, las conclusiones ni los archivos locales. Los cambios exigen una sesión y una revisión vigente del registro. Solo el titular del perfil y la administración pueden consultar la ficha. La afiliación es independiente de los permisos para editar el sitio en Sites.

## Editar y reconstruir

Requisitos de desarrollo para la distribución completa — Python 3.10 o posterior, Node 24 y npm. Para la edición autónoma basta Python. Las pruebas de perfiles utilizan una base SQLite efímera con identidades ficticias.

```sh
python3 build.py
node test.mjs
node test-guild.mjs
GUILD_EXPORT=../salida python3 build.py
```

El generador reemplaza la carpeta derivada `public/` y actualiza `worker/shell.mjs`. El ZIP incluye las fuentes y las pruebas. El archivo `public/guild-offline.html` funciona directamente. El servicio de cuentas requiere la aplicación alojada.

Para una instalación nueva en Sites, usar el identificador del proyecto de destino en `.openai/hosting.json` a partir de `hosting.example.json`. Conservar el enlace `d1` con valor `DB`. Configurar `GUILD_OWNER_EMAIL` como secreto de producción con el correo de la cuenta titular antes de abrir las solicitudes. La migración aditiva está en `drizzle/0001_guild.sql`. El ZIP no contiene secretos ni datos de miembros. En el proyecto configurado, instalar con `npm ci`, regenerar con `python3 build.py` y compilar con `npm run build`. Publicar mediante Sites para aplicar las migraciones. Los cambios de titularidad requieren revisar el secreto y la identidad vinculada en la base.

El servidor depende de la identidad verificada por la pasarela de Sites. No exponer el servidor de desarrollo o el Worker de forma que un visitante pueda definir las cabeceras de identidad. Un servidor estático por sí solo carece de este servicio.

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

`node test.mjs` cubre la ida y vuelta de los JSON, entradas dañadas, duplicados, límites, filtros, notas, procedencia, hashes y las nueve vistas en los cuatro idiomas sin acceso a red. Para la revisión visual, comprobar la navegación con teclado, cambiar el idioma con filtros activos y volver a abrir la edición autónoma.

## Créditos

Sello original de Fox Malapinta procedente de Malapinta 1.1.0. Favicon vectorial simplificado del zorro. Grabados creados para esta edición mediante generación asistida. Newsreader y DM Sans se incluyen como subconjuntos locales con sus licencias SIL Open Font License en `fonts/`. Los contenidos DEMO se han preparado para uso educativo local.

Autoría y créditos · https://www.alawise.es/1-s
