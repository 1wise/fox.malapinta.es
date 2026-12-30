"""T42 contact: no account credentials, no public mailbox/relay, no local message DB."""
import base64, hashlib, hmac, html, ipaddress, json, os, re, secrets, smtplib, socket, ssl, time
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

CANONICAL = 'https://t42.pro'
RECIPIENT = 'info@t42.pro'
SENDER = 'formulario@t42.pro'
MAIL_HOST = 'mail.t42.pro'
SOURCES = {
    't42': 'https://t42.pro', 't42-www': 'https://www.t42.pro',
    'fox-ask-jeeves': 'https://fox.ask-jeeves.pro', 'fox-t42': 'https://fox.t42.pro',
    'labyrinth': 'https://labyrinth.t42.pro', 'fox-malapinta': 'https://fox.malapinta.es',
    'camelot': 'https://camelot.t42.pro', 'go-t42': 'https://go.t42.pro',
    'alawise': 'https://alawise.es', 'alawise-www': 'https://www.alawise.es',
    '1wise': 'https://1wise.es', '1wise-www': 'https://www.1wise.es',
}
GIT = {
    'fox-ask-jeeves': 'https://github.com/1wise/fox.malapinta.es/tree/edicion/fox-crawler-preliminar',
    'fox-malapinta': 'https://github.com/1wise/fox.malapinta.es',
    'fox-t42': 'https://github.com/1wise/fox.t42.pro',
    'labyrinth': 'https://github.com/1wise/labyrinth.t42.pro',
    'camelot': 'https://github.com/1wise/camelot.t42.pro',
    'alawise': 'https://github.com/1wise/Alawise.es',
}
TOPICS = {'consulta':'Consulta general','permiso':'Licencias y autorizaciones','correccion':'Corrección documental','colaboracion':'Colaboración formativa'}
SECRET = secrets.token_bytes(32)
MAX_BODY=8192
PATH_RE = re.compile(r'/[A-Za-z0-9_./%~+-]{0,179}\Z')
EMAIL_RE = re.compile(r'[A-Za-z0-9.!#$%&\x27*+/=?^_\x60{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9.-]{0,190}[A-Za-z0-9])?\.[A-Za-z]{2,63}\Z')
def b64(data): return base64.urlsafe_b64encode(data).decode().rstrip('=')
def unb64(data): return base64.urlsafe_b64decode(data+'='*((-len(data))%4))
def source_meta(query, referrer):
    source=query.get('origen',['t42'])[0]
    if source not in SOURCES: source='t42'
    path=query.get('pagina',['/'])[0]
    if not PATH_RE.fullmatch(path) or path.startswith('//') or '..' in path: path='/'
    observed=''
    try:
        r=urlsplit(referrer)
        candidate=r.scheme+'://'+r.netloc.lower()
        if candidate in SOURCES.values() and not r.username and not r.password:
            observed=candidate
    except ValueError: pass
    return {'source':source,'page':path,'observed':observed}
def token(meta, now=None):
    payload=b64(json.dumps(dict(meta,ts=int(time.time() if now is None else now),nonce=secrets.token_hex(12)),separators=(',',':')).encode())
    return payload+'.'+b64(hmac.digest(SECRET,payload.encode(),'sha256'))
def verify(value, now=None):
    if len(value)>1200: raise ValueError('token inválido')
    try:
        data,sig=value.split('.',1)
        if not hmac.compare_digest(b64(hmac.digest(SECRET,data.encode(),'sha256')),sig):raise ValueError()
        d=json.loads(unb64(data))
        age=(time.time() if now is None else now)-d['ts']
        if not 0<=age<=3600 or d['source'] not in SOURCES or not PATH_RE.fullmatch(d['page']) or d['observed'] not in ['',*SOURCES.values()]: raise ValueError()
        return d
    except (ValueError,KeyError,TypeError,UnicodeError):raise ValueError('Formulario caducado o inválido; vuelve a abrirlo.') from None
def validated(raw, origin):
    if origin and origin not in {CANONICAL,'https://www.t42.pro'}: raise ValueError('Origen de envío no válido.')
    try: fields=parse_qs(raw.decode('utf-8'),keep_blank_values=True,strict_parsing=True,max_num_fields=8,errors='strict')
    except (ValueError,UnicodeError): raise ValueError('Formulario inválido.') from None
    if set(fields)!={'token','topic','email','message','website','notice'} or any(len(v)!=1 for v in fields.values()):raise ValueError('Formulario incompleto.')
    f={k:v[0] for k,v in fields.items()}
    meta=verify(f['token'])
    if f['website']:raise ValueError('Formulario inválido.')
    if f['notice']!='1':raise ValueError('Lee el aviso de privacidad antes de enviar.')
    if f['topic'] not in TOPICS:raise ValueError('Tema no válido.')
    email=f['email'].strip()
    if email and (len(email)>254 or not EMAIL_RE.fullmatch(email) or '..' in email):raise ValueError('Dirección de correo no válida.')
    message=f['message'].strip()
    if not 10<=len(message)<=2000 or any(ord(c)<32 and c not in '\n\r\t' for c in message):raise ValueError('Escribe entre 10 y 2000 caracteres.')
    return f['topic'],email,message,meta
def ip_value(value):
    try:return str(ipaddress.ip_address(value))
    except ValueError:return 'no disponible'
def make_message(topic,email,message,meta,ip):
    m=EmailMessage()
    m['From']='T42 Formulario <'+SENDER+'>'
    m['To']=RECIPIENT
    m['Subject']='T42 contacto · '+TOPICS[topic]
    if email:m['Reply-To']=email
    m.set_content('Consulta recibida por el formulario institucional T42.\n\n'
        +'Tema: '+TOPICS[topic]+'\n'
        +'Web declarada: '+SOURCES[meta['source']]+'\n'
        +'Dirección declarada: '+SOURCES[meta['source']]+meta['page']+'\n'
        +'Origen comunicado por navegador (no autenticado): '+(meta['observed'] or 'no disponible')+'\n'
        +'IP observada por Nginx: '+ip+'\n'
        +'Correo de respuesta: '+(email or 'no facilitado')+'\n\n'
        +'Mensaje:\n'+message+'\n')
    return m
class PinnedSMTP(smtplib.SMTP):
    def _get_socket(self, host, port, timeout):
        return socket.create_connection((os.environ['T42_CONTACT_SMTP_IP'],port),timeout)
def deliver(m):
    with PinnedSMTP(MAIL_HOST,25,timeout=7,local_hostname='t42.pro') as smtp:
        smtp.ehlo()
        smtp.starttls(context=ssl.create_default_context())
        smtp.ehlo()
        refused=smtp.send_message(m,from_addr=SENDER,to_addrs=[RECIPIENT])
        if refused:raise smtplib.SMTPException('recipient refused')
def render(meta,notice='',success=False):
    e=html.escape
    git=GIT.get(meta['source'],'https://github.com/1wise')
    head='''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>T42 · Correspondencia</title><style>
    :root{color-scheme:light dark}*{box-sizing:border-box}body{margin:0;padding:18px;font:16px/1.55 system-ui,sans-serif;overflow-wrap:anywhere}main{max-width:680px;margin:auto}h1{font:700 1.55rem/1.2 system-ui;margin:0 0 10px}p{margin:8px 0 16px}label,select,input,textarea{display:block;width:100%;font:inherit}label{font-weight:600;margin:13px 0 6px}input,select,textarea,button{border:1px solid #777;border-radius:6px;padding:9px;background:Canvas;color:CanvasText}textarea{min-height:132px;resize:vertical}.sr{position:absolute;left:-10000px;width:1px;height:1px;overflow:hidden}.notice{border:1px solid #8b8551;padding:12px;border-radius:6px}.check{display:flex;gap:9px;align-items:flex-start;font-weight:400;font-size:.92rem}.check input{width:auto;flex-shrink:0;margin-top:5px}button{font-weight:700;cursor:pointer;margin:14px 0}small{font-size:.84em}a{color:LinkText}</style></head><body><main><h1>Correspondencia T42</h1>'''
    top=f'<p>Proyecto: <strong>{e(SOURCES[meta["source"]])}</strong> · <a href="{e(git)}" rel="noopener noreferrer" target="_blank">Git del proyecto</a></p>'
    if notice:top+=f'<p class="notice" role="status">{e(notice)}</p>'
    if success:return head+top+'<p>La consulta ha sido aceptada por nuestro servidor de correo. No se publica en la web.</p><p><a href="/contacto/">Nueva consulta</a></p></main></body></html>'
    options=''.join(f'<option value="{k}">{e(v)}</option>' for k,v in TOPICS.items())
    return head+top+f'''<form method="post" action="https://t42.pro/contacto/" accept-charset="UTF-8">
    <input type="hidden" name="token" value="{e(token(meta))}">
    <label for="topic">Asunto</label><select name="topic" id="topic">{options}</select>
    <label for="email">Correo de respuesta (opcional)</label><input id="email" name="email" type="email" maxlength="254" autocomplete="email">
    <label for="message">Mensaje</label><textarea id="message" name="message" rows="6" minlength="10" maxlength="2000" required></textarea>
    <div class="sr" aria-hidden="true"><label for="website">Dejar vacío</label><input type="text" name="website" id="website" tabindex="-1" autocomplete="off"></div>
    <p><small>Canal para consultas de adultos y organizaciones. No incluyas datos de menores, contraseñas, información sensible ni evidencias confidenciales. La web/dirección de procedencia declarada, el origen que comunique el navegador y la IP observada se remiten con el mensaje a info@t42.pro para atender la consulta y prevenir abusos. No se publican ni se usan para perfilar. No hay archivos adjuntos ni lista pública de mensajes.</small></p>
    <label class="check"><input name="notice" type="checkbox" value="1" required>He leído el aviso y deseo enviar esta consulta.</label>
    <button type="submit">Enviar consulta</button>
    </form><p><small>También puedes escribir directamente a <a href="mailto:info@t42.pro">info@t42.pro</a>.</small></p></main></body></html>'''
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def answer(self,status,body):
        raw=body.encode('utf-8')
        self.send_response(status); self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; form-action https://t42.pro; base-uri 'none'; frame-ancestors "+" ".join(SOURCES.values()))
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(raw))); self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        u=urlsplit(self.path)
        if u.path!='/contacto/':return self.answer(404,'No encontrado')
        try:q=parse_qs(u.query,max_num_fields=5)
        except ValueError:q={}
        self.answer(200,render(source_meta(q,self.headers.get('X-T42-Referrer',''))))
    def do_POST(self):
        if urlsplit(self.path).path!='/contacto/':return self.answer(404,'No encontrado')
        meta=source_meta({},'')
        try:
            if self.headers.get_content_type()!='application/x-www-form-urlencoded':raise ValueError('Formato no admitido.')
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=MAX_BODY:return self.answer(413,'Formulario demasiado grande.')
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError('Formulario incompleto.')
            topic,email,message,meta=validated(raw,self.headers.get('Origin',''))
        except (ValueError,OSError) as exc:return self.answer(400,render(meta,str(exc)))
        try:deliver(make_message(topic,email,message,meta,ip_value(self.headers.get('X-T42-Client-IP',''))))
        except (OSError,smtplib.SMTPException,KeyError):
            return self.answer(503,render(meta,'No se pudo entregar el mensaje. No se ha confirmado su envío; escribe a info@t42.pro o inténtalo de nuevo.'))
        self.answer(200,render(meta,'Consulta aceptada',True))
if __name__=='__main__':
    ipaddress.ip_address(os.environ['T42_CONTACT_SMTP_IP'])
    ThreadingHTTPServer(('127.0.0.1',8792),Handler).serve_forever()
