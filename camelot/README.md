# Camelot · backend nativo G1.11-rc1

Basado en G1.10 (commit 5cc546599b38cb3d6c6c8fc6f57102ae4e9c44f9).
Esta rama es una **preproducción**, independiente de Sites. No migra perfiles,
libros, claves de Avatar ni otros datos reales. No abre puertos en Internet.
No cambia Nginx, DNS, ni la réplica pública G1.10. Nunca ejecutar `build.py`
sobre el árbol estático que Nginx sirve en producción.

## Diseño

- Node.js 24 y SQLite mediante node:sqlite. No requiere npm ni otro daemon de BD.
- Reutiliza las cuatro migraciones, el contrato /api/guild y las reglas probadas
  del Worker. El adaptador nativo verifica la cookie de sesión, elimina identidad
  Sites recibida del cliente y reconstruye la identidad interna. Los roles
  y distintivos siguen siendo independientes.
- Provisión cerrada por consola: identidad local con usuario seudónimo y secreto
  aleatorio de alta entropía (no se envía por correo ni se guarda en Git). Se
  guarda sólo el verificador scrypt salado; la sesión dura ocho horas y su
  token tampoco se almacena en claro. La rotación invalida sesiones. No hay
  autorregistro público ni recuperación por correo en esta RC.
- Los depósitos privados y perfiles están en SQLite, no en la raíz web.
  JSON y HTML autónomo se mantienen exportables. El build nativo cambia únicamente
  las conexiones a cuentas y sus etiquetas; la página/HTML de Sites conserva
  su comportamiento anterior. Los textos formativos no cambian.
- La entrega automática de Avatar está deshabilitada; Sites sigue siendo la
  única recepción real. Los lotes de prueba no representan publicaciones reales.

## Pruebas reproducibles, sin credenciales reales

```bash
python3 camelot/build-native.py
node camelot/test-native.mjs
for t in test-guild.mjs test-libros.mjs test-oficio.mjs test-avatar.mjs test-colecciones.mjs test.mjs; do node "$t" || break; done
```

El primer test arranca HTTP local, crea identidades ficticias, activa titular,
aprueba aprendices, deposita un libro, intenta leerlo con otro aprendiz y con
el titular, rechaza una cabecera de identidad falsificada y un origen ajeno,
reinicia, restaura una copia SQLite, exige nuevo acceso y verifica que se conserva el libro, cierra y rota
sesiones. No prueba la UI en el navegador real ni la configuración de Fedora.

## Instalar en Camelot exclusivamente para pruebas privadas

Desde el checkout de esta rama, como enki. Mantener la sesión SSH de WireGuard.

```bash
node --version   # v24
python3 camelot/build-native.py
node camelot/test-native.mjs
getent passwd foxguild || sudo useradd --system --no-create-home --shell /sbin/nologin foxguild
sudo install -d -m 755 /opt/fox-guild/stage
sudo rsync -a --chown=root:root --chmod=D755,F644 \
  camelot worker src drizzle public-native package.json /opt/fox-guild/stage/
sudo install -d -o foxguild -g foxguild -m 700 /var/lib/fox-guild-stage
sudo restorecon -RF /opt/fox-guild /var/lib/fox-guild-stage
sudo install -m 644 camelot/fox-guild-stage.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fox-guild-stage
sudo systemctl is-active fox-guild-stage
sudo ss -ltnp | grep ':8046'
curl -fsS http://127.0.0.1:8046/api/guild
```

Debe escuchar exclusivamente en 127.0.0.1:8046, con respuesta {"auth":false}.
**No** añadir el puerto al firewall. Si el servicio falla, consultar
`sudo journalctl -u fox-guild-stage -n 30 --no-pager`. No desactivar SELinux.

Crear sólo credenciales ficticias de laboratorio desde la consola local.
El comando imprime el secreto una vez. No copiar ese resultado a ningún chat:

```bash
sudo -u foxguild env GUILD_DB=/var/lib/fox-guild-stage/guild.sqlite \
  node /opt/fox-guild/stage/camelot/admin.mjs create ensayo-titular --owner
sudo -u foxguild env GUILD_DB=/var/lib/fox-guild-stage/guild.sqlite \
  node /opt/fox-guild/stage/camelot/admin.mjs create ensayo-aprendiz
```

Bebé: `ssh -N -p 47474 -L 8046:127.0.0.1:8046 enki@10.42.0.46`.
Abre http://127.0.0.1:8046/cuenta/ en tu navegador (loopback local).
Entrar con el titular y activar administración; salir por el formulario de
cierre de sesión; entrar con el aprendiz y solicitar perfil (alias de ficción).
Volver al titular, aprobar; acceder con el aprendiz y depositar un relato de
ficción. Confirmar que el titular no ve el texto privado desde su cuenta.
El puerto remoto está aislado y el transporte SSH cifra este ensayo.

## Backup y restauración de la base de pruebas

```bash
sudo -u foxguild env GUILD_DB=/var/lib/fox-guild-stage/guild.sqlite \
 node /opt/fox-guild/stage/camelot/admin.mjs check
sudo install -d -o foxguild -g foxguild -m 700 /var/lib/fox-guild-stage/backup
sudo -u foxguild env GUILD_DB=/var/lib/fox-guild-stage/guild.sqlite \
 node /opt/fox-guild/stage/camelot/admin.mjs backup /var/lib/fox-guild-stage/backup/ensayo.sqlite
```

SQLite backup API garantiza una copia consistente aun con WAL. La copia se sanea sin sesiones, sin interrumpir las sesiones vivas. Al recuperar una copia antigua se exige nuevo acceso y hay que reconciliar las rotaciones de credenciales, bajas y decisiones de permisos posteriores a esa copia antes de reabrir. No copiar sólo
el .sqlite vivo con cp. La copia contiene identidades, depósitos y verificadores:
mantener permisos 0600 y no subirla a Git. La RC restaura y prueba sobre otra
base; no sustituir una base activa sin detener el servicio y validar la copia.

## Antes de activar en producción

Probar navegador y servicio después de reiniciar, aislamiento de cuentas y
recuperación. Cambiar a una base nueva de producción y TLS de la sede, no reutilizar
la base de pruebas. Definir alta de nuevas identidades, revocación, recuperación,
retención/baja y límites de peticiones; no copiar usuarios de Sites sin un
procedimiento de migración y consentimiento apropiado. Mantener Sites como
único escritor real hasta decidir el corte. La recepción automática Avatar
se activa por separado y requiere clave nueva y comprobación de una entrega
admisible. No utilizar datos reales en este ensayo.

La RC no constituye un servicio de identidad auditado ni listo para registro
público. El acceso público nativo necesitará una configuración Nginx de proxy
con HTTPS, límites de peticiones, sin cabeceras de identidad externas y con
un plan de rollback.

## Producción: distinguir publicación, datos y retorno

La unidad `fox-guild.service` usa un árbol raíz y una base nueva, separados del
ensayo, y escucha sólo en 127.0.0.1:8047. La plantilla Nginx
`fox.malapinta.es.nginx.conf` conserva el challenge ACME y el certificado
existentes; revisar su compatibilidad con la configuración local antes de
activarla. Con SELinux activo, verificar el permiso de proxy necesario para
ese destino local; no deshabilitar SELinux ni abrir el puerto en el firewall.
La ingestión externa de Avatar permanece deshabilitada.

La apertura inicial es sólo por credenciales aleatorias emitidas por consola;
no es autorregistro público. Sites conserva sus datos y no se importa de forma
implícita. Resolver primero cualquier perfil o depósito real existente allí.
Después de habilitar datos reales en Camelot, un rollback de código o routing
no debe sustituir ni recuperar una base antigua ni dirigir silenciosamente a
otro servicio de identidad. Cerrar temporalmente las escrituras de cuenta si
el backend no está disponible; preservar la SQLite actual.
