from pathlib import Path
import sys
ask,guild=map(Path,sys.argv[1:3])
# Explicit match wins over any existing ^~ or generic regex; proxy URI explicit.
block=''.join(f"""
    location = /noc-archivo.{ext} {{
        limit_req zone=fox_archive_rate burst=5 nodelay;
        limit_req_status 429;
        limit_except GET {{ deny all; }}
        proxy_pass_request_headers off;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Host $host;
        proxy_pass http://127.0.0.1:8790/noc-archivo.{ext};
        proxy_connect_timeout 3s;
        proxy_read_timeout 20s;
    }}
""" for ext in ('html','json'))
for p,mark in [(ask,'root /opt/fox-ask-jeeves/0.2.0/dist;'),(guild,'root /srv/www/fox.malapinta.es/guild-native-current;')]:
    s=p.read_text()
    assert s.count(mark)==1 and 'noc-archivo' not in s and 'fox_archive_rate' not in s
    s=s.replace(mark,mark+'\n'+block,1)
    if p==ask:s='limit_req_zone $binary_remote_addr zone=fox_archive_rate:10m rate=2r/s;\n'+s
    p.write_text(s)
