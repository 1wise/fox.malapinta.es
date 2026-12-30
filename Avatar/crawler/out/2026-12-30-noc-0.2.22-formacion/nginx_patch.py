from pathlib import Path
import sys
for path,mark in [(sys.argv[1],'root /opt/fox-ask-jeeves/0.2.0/dist;'),(sys.argv[2],'root /srv/www/fox.malapinta.es/guild-native-current;')]:
    p=Path(path);s=p.read_text()
    assert s.count(mark)==1 and 'location = /noc-formacion.' not in s and 'location = /noc-etiquetas.' not in s and 'fox_archive_rate' in s
    block=''.join(f"""
    location = /{name}.{ext} {{
        limit_req zone=fox_archive_rate burst=5 nodelay;
        limit_req_status 429;
        limit_except GET {{ deny all; }}
        proxy_pass_request_headers off;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Host $host;
        proxy_pass http://127.0.0.1:8790/{name}.{ext};
        proxy_connect_timeout 3s;
        proxy_read_timeout 20s;
    }}
""" for name in ('noc-formacion','noc-etiquetas') for ext in ('html','json'))
    p.write_text(s.replace(mark,mark+'\n'+block,1))
