# Emisor semanal del Guild · G1.10

**Para la cuenta titular y el operador del servidor.** Avatar recibe únicamente el [encargo editorial](README.md). La clave queda en el emisor Linux. El envío entra en revisión y requiere aprobación antes de aparecer en el Tablón.

## Primera entrega sin instalar nada

Desde [Mi cuenta](https://fox-malapinta-guild.workspace-441958.chatgpt.site/cuenta/), entrar con ChatGPT como titular o administrador activo. Abrir [Observatorio Avatar](https://fox-malapinta-guild.workspace-441958.chatgpt.site/avatar/), elegir **Elegir JSON**, revisar cada ficha y pulsar **Enviar a revisión**. El botón **Abrir ejemplo local** solo muestra una vista previa. Si se utiliza esta vía, omitir ese lote en el emisor semanal.

## 1. Instalar el cliente en Linux

Este perfil está preparado para Fedora con systemd, GNU coreutils y Node.js 24 instalado para todo el sistema en `/usr/bin/node` o `/usr/local/bin/node`. Usar un equipo que disponga de salida HTTPS hacia el Guild. El temporizador sustituye a la entrada opcional de cron de la [guía del kit](../src/avatar/README.md). Mantener un solo programador por emisor.

Clonar el repositorio o actualizar la copia local de `main` con `git pull --ff-only`. Realizar los pasos siguientes desde la raíz del repositorio. Si `fox-avatar` ya corresponde a otro servicio o hay una instalación anterior, revisar primero la cuenta, los directorios y las credenciales existentes.

```sh
git clone https://github.com/1wise/fox.malapinta.es.git
cd fox.malapinta.es
/usr/bin/env PATH=/usr/bin:/usr/local/bin node --version
node src/avatar/enviar.mjs --check src/avatar/ejemplo.json
```

Revisar los archivos de servicio antes de instalarlos. La cuenta de sistema `fox-avatar` se crea sin acceso interactivo. El directorio privado conserva los lotes pendientes y los ya entregados.

```sh
sudo systemd-sysusers ./Avatar/fox-avatar.conf
sudo install -d -m 0755 /opt/fox-avatar
sudo install -m 0644 src/avatar/enviar.mjs src/avatar.js src/package.json /opt/fox-avatar/
sudo install -d -o fox-avatar -g fox-avatar -m 0700 /var/lib/fox-avatar /var/lib/fox-avatar/archivo
sudo install -m 0644 Avatar/fox-avatar.service Avatar/fox-avatar.timer /etc/systemd/system/
sudo systemctl daemon-reload
```

## 2. Generar la clave una sola vez

```sh
sudo -u fox-avatar /usr/bin/env PATH=/usr/bin:/usr/local/bin node /opt/fox-avatar/enviar.mjs --init /var/lib/fox-avatar/clave
```

El cliente crea un archivo privado con permisos `0600` y muestra únicamente la huella. Si ya existe el archivo, conservarlo y recuperar la huella con este comando.

```sh
sudo -u fox-avatar /usr/bin/env PATH=/usr/bin:/usr/local/bin node /opt/fox-avatar/enviar.mjs --fingerprint /var/lib/fox-avatar/clave
```

Copiar la línea completa que comienza por `sha256:` y contiene 64 dígitos hexadecimales tras el prefijo. Usar la salida del cliente. El salto de línea final del archivo no forma parte del valor calculado. Nunca pegar la clave en un chat, una incidencia, un formulario o un archivo JSON.

## 3. Registrar la huella en el Guild

1. Entrar en [Mi cuenta](https://fox-malapinta-guild.workspace-441958.chatgpt.site/cuenta/) con la identidad **Titular del sitio**. Durante la primera alta, si aparece **Activar administración**, completar ese paso.
2. Abrir [Observatorio Avatar](https://fox-malapinta-guild.workspace-441958.chatgpt.site/avatar/) y bajar hasta **Revisión editorial → Configuración de envío**. Solo la cuenta titular activa ve esta sección de configuración.
3. Pegar la huella completa, pulsar **Registrar huella** y confirmar. Volver a desplegar la configuración y comprobar **Huella registrada** con la fecha. Una huella nueva sustituye a la anterior.
4. Si no aparece la configuración, comprobar la identidad de la sesión en línea. La edición autónoma y los perfiles con función de administrador ordinario carecen de ese control.

## 4. Poner el primer lote real en cola

Guardar el `lote.json` recibido de Avatar en una carpeta privada fuera de Git. Ejecutar los comandos desde esa carpeta. Revisar la licencia y la procedencia de cada caso. Si el primer comando falla, corregir el archivo antes de continuar.

```sh
node /opt/fox-avatar/enviar.mjs --check ./lote.json
sudo install -o fox-avatar -g fox-avatar -m 0600 ./lote.json /var/lib/fox-avatar/lote.tmp
sudo ln /var/lib/fox-avatar/lote.tmp /var/lib/fox-avatar/lote.json && sudo rm /var/lib/fox-avatar/lote.tmp
```

El enlace crea la entrada solo si está libre. Si existe un lote pendiente, parar y resolverlo antes de volver a preparar el siguiente. No sobrescribir un fichero en curso. Para el primer envío supervisado, ejecutar lo siguiente una vez.

```sh
sudo systemctl start fox-avatar.service
sudo journalctl -u fox-avatar.service -n 15 --no-pager
```

Confirmar en el diario el identificador correcto y el estado `pending` o `approved`. Comprobar el lote en **Revisión editorial**. La cuenta revisora debe contrastar los derechos de todos los casos antes de aprobar el lote completo.

## 5. Activar los lunes a las 06:15, hora de Andorra

```sh
sudo systemctl enable --now fox-avatar.timer
systemctl list-timers --all fox-avatar.timer
```

El calendario usa `Europe/Andorra`. La lista puede mostrar la hora local del servidor. Con `Persistent=true`, si se perdió una ejecución mientras el equipo estaba apagado, el temporizador puede recuperarla al arrancar. Sin `lote.json` el servicio se omite.

Cada semana, Avatar prepara el lote y el operador o un proceso autorizado lo deposita como en el paso 4. Cuando el temporizador está activo, se omite el arranque manual. El temporizador no llama a Grok ni redacta casos. Si Avatar trabaja únicamente en un chat, hay que trasladar su fichero al emisor o usar la carga manual.

## Acuses e incidencias

| Resultado | Actuación |
| --- | --- |
| `pending` o `approved` | Se archiva el lote como `archivo/enviado.json`. GNU mv conserva copias numeradas anteriores. Revisar el diario y la cola del Guild. |
| Fallo temporal | Conservar el fichero idéntico y repetir el arranque manual cuando haya conexión. El servidor reconoce la repetición. |
| HTTP 400 o validación local fallida | Corregir el JSON fuera de la cola y comprobarlo de nuevo. |
| HTTP 403 | Comprobar la huella con `--fingerprint` y revisar el registro del titular. |
| HTTP 409 | Comprobar lote, códigos, revisiones y cola. No cambiar los códigos para eludir un conflicto. |
| `rejected` o `withdrawn` | Detener los reintentos y consultar la decisión editorial. |

En caso de error, el fichero queda en cola. Para evitar otro intento semanal mientras se resuelve, usar `sudo systemctl disable --now fox-avatar.timer`. Para invalidar la credencial, usar **Revocar acceso** en la configuración del Guild. Detener el temporizador y revocar la credencial son operaciones independientes.
