from pathlib import Path
import sys
for path,mark in [(sys.argv[1],'root /opt/fox-ask-jeeves/0.2.0/dist;'),(sys.argv[2],'root /srv/www/fox.malapinta.es/guild-native-current;')]:
    p=Path(path);s=p.read_text()
    assert s.count(mark)==1 and 'location = /noc-referencia.' not in s and 'location = /noc-referencia-solicitar' not in s and 'fox_archive_rate' in s
    routes=''.join(f"""
    location = /noc-referencia.{ext} {{
        limit_req zone=fox_archive_rate burst=5 nodelay;
        limit_req_status 429;
        limit_except GET {{ deny all; }}
        proxy_pass_request_headers off;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Host $host;
        proxy_pass http://127.0.0.1:8790/noc-referencia.{ext};
        proxy_connect_timeout 3s;
        proxy_read_timeout 25s;
    }}
""" for ext in ('html','json'))
    routes+="""
    location = /noc-referencia-solicitar {
        limit_req zone=fox_archive_rate burst=2 nodelay;
        limit_req_status 429;
        limit_except POST { deny all; }
        client_max_body_size 512;
        proxy_pass_request_headers off;
        proxy_pass_request_body on;
        proxy_set_header Content-Type $content_type;
        proxy_set_header Content-Length $content_length;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_pass http://127.0.0.1:8790/noc-referencia-solicitar;
        proxy_connect_timeout 3s;
        proxy_read_timeout 25s;
    }
"""
    p.write_text(s.replace(mark,mark+'\n'+routes,1))
