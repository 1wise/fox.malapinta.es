# T42 · Correspondencia central v1.0.0

Código original 1wise / OpenMinds, CC BY 4.0 dentro de su alcance original, sin relicenciar dependencias ni contenidos de terceros.

- Excalibur: servicio de formulario central local, HTTPS mediante el vhost existente de t42.pro. El SMTP local privado entrega únicamente a info@t42.pro mediante STARTTLS validado con el certificado de mail.t42.pro. No utiliza credenciales del buzón, SMTP externo ni almacena una base de mensajes. Se conserva el correo en el buzón del destinatario.
- Nginx limita consultas y sobrescribe el dato de IP con la dirección realmente observada; no se confía en X-Forwarded-For proporcionado por clientes. El origen web y la ruta son declarativos, se limitan a proyectos conocidos y se distinguen de la cabecera Referer cuando el navegador la ofrece. No se almacenan parámetros del referer, no se geolocaliza ni se perfila al visitante. El aviso explica la recopilación de IP y email opcional. Canal institucional para adultos, sin adjuntos o datos de menores.
- Camelot: cambio de navegación y página de contacto incrustada. Crawler, estado y turnos no cambian. Sólo la página de contacto puede incrustar t42.pro; se incluye enlace directo para Links y el Git correspondiente.
- El envío público requiere activar el servicio real en Excalibur. Las pruebas locales no envían correo.

## Despliegue
Primero ejecutar en Excalibur `sudo bash install-excalibur.sh IP_PRIVADA_SMTP` (IP privada local del listener de Postfix T42); revisar el formulario y enviar una consulta de prueba a la propia cuenta. Después ejecutar en Camelot `sudo bash install-camelot.sh`, sobre la 0.2.2 instalada; la prueba verifica los hashes exactos de las tres piezas de presentación. No detiene el crawler. Ambos scripts guardan copia y revierten si falla la activación.

Para otras webs, reutilizar el iframe central y el enlace; usar uno de los identificadores de origen conocidos en `contact.py`, indicando únicamente la ruta sin consulta. Añadir origen nuevo a la lista de confianza mediante revisión, no mediante entrada arbitraria del visitante. Ejemplo:

```html
<iframe src="https://t42.pro/contacto/?origen=fox-t42&amp;pagina=/" title="Contacto T42" referrerpolicy="origin" style="width:100%;height:760px;border:0" loading="lazy"></iframe>
<p><a href="https://t42.pro/contacto/?origen=fox-t42&amp;pagina=/">Formulario directo</a> · <a href="https://github.com/1wise/fox.t42.pro">Git</a></p>
```

Si la web tiene CSP, permitir `frame-src https://t42.pro` sólo en su página de contacto. No permitir scripts o nuevas APIs al crawler por esta modificación.
