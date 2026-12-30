# FOX Ask-Jeeves 0.2.4 · Taller monomodel assisted

Caso de uso delimitado: orientación formativa para sysadmins y preparación de ejercicios FOX T42. 
Entradas: catálogo bibliográfico de la biblioteca (sólo título, enlace, nota editorial propia y derechos), proyección pública de avisos CERT-FR cubiertos por Licence Ouverte 2.0, Atlas de 288 conceptos ficticios Avatar/AlaWise. No se abre ninguna URL externa, no se usa la base privada, no se reproduce correo ni material con permisos pendientes. El resultado de búsqueda BM25 se genera de forma determinista con identificadores y huellas; un modelo elegido ayuda a razonar sobre ese contexto, no tiene autoridad sobre la publicación ni sobre la VM. Sin votación ni fallback automático.

- Vista pública `/taller-rag.html`: selección de corpus, disciplina, etiqueta, consulta y un único modelo; exportación JSON real, sin inferencia pública, sin JavaScript, sin claves. Aviso visible de URL pública y límites Nginx. Todos los menús enlazan al juego https://fox.t42.pro/.
- Cliente de operador `fox_rag.py`: opcional `--ask` llama exactamente a un modelo, sin sustitución. Los modelos propios se descubren en la IP privada de Excalibur, puertos 17001/17003/17005. Se puede especificar el identificador exacto si no hay un único modelo anunciado. Configuración de proveedor externo explícita, clave solicitada localmente sin eco ni almacenamiento. No se cobra ni se exponen servicios de inferencia en FOX.
- API externas: OpenAI, Gemini, Claude, Mistral y DeepSeek; opción compatible para otros proveedores mediante una base HTTPS oficial indicada por el operador. Los ejemplos de compatibilidad se han contrastado con documentación [OpenAI](https://platform.openai.com/docs/api-reference/chat/create), [Gemini](https://ai.google.dev/gemini-api/docs/openai), [Claude](https://docs.anthropic.com/en/api/messages), [Mistral](https://docs.mistral.ai/api/endpoint/chat), [DeepSeek](https://api-docs.deepseek.com/). El operador indica nombre de modelo vigente; no hay catálogo de precios asumido. Las pruebas de adaptadores son sin red, no se han gastado tokens ni dinero.

## Despliegue
Sobre la versión 0.2.3 exacta en Camelot: `sudo bash apply.sh`. Se conserva biblioteca JSON, estado, timer, cadencia y bases privadas. La API sólo se reinicia para cargar la vista y exportación. Copia y rollback incluidos.
 
## CLI (desde Camelot)

Exportar sin inferencia:
```bash
cd /opt/fox-ask-jeeves/0.2.0
.venv/bin/python fox_rag.py --query 'HNDL' --tag PostQuantum --collection biblioteca --model gemma > contexto.json
```

Una consulta local, usando la IP privada del servidor de modelos:
```bash
.venv/bin/python fox_rag.py --query '¿Cómo priorizar una transición postcuántica?' --tag PostQuantum --model gemma --local-host IP_PRIVADA_EXCALIBUR --ask
```

Una consulta externa, sólo si el operador acepta enviar la consulta y el contexto público al proveedor (puede facturarse):
```bash
.venv/bin/python fox_rag.py --query '¿Cómo priorizar una transición postcuántica?' --tag PostQuantum --model mistral --model-id MODELO_VIGENTE --allow-external --ask
```
Para otro API OpenAI-compatible, `--model compatible --api-base BASE_HTTPS_OFICIAL --model-id MODELO`. El usuario debe verificar el proveedor y sus condiciones. No introducir datos privados ni secretos en consultas. La clave de API se introduce en el terminal, nunca en la URL, Git o el formulario público. No se usa ningún proveedor sin la elección y autorización de la persona que ejecuta el cliente.

Aportaciones originales 1wise / OpenMinds CC BY 4.0 dentro de su alcance; se respetan licencias documentales y derechos de terceros.
