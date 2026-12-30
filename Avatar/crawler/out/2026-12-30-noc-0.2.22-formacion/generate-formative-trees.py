"""One-time generator: curate themes; bind immutable Atlas codes by ordinal."""
import json, argparse
from pathlib import Path
ap=argparse.ArgumentParser()
ap.add_argument('--atlas-data',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args()
root=args.atlas_data
alerts=json.loads((root/'top144-alertas.json').read_text())['avisos']
linux=json.loads((root/'top144-mantenimiento.json').read_text())['piezas']
# Taxonomy IDs refer to documentary tags; themes are educational paths, not incident classes.
disciplines=[
 ('datos','Datos','datos',[
 ('integridad-copia','Integridad y comprobación de copias','integridad','integridad de una copia'),
 ('respaldo-datos','Respaldo y recuperación','respaldo','vigencia y utilidad del respaldo'),
 ('esquemas-datos','Esquemas y cambios','esquemas-datos','compatibilidad de un esquema'),
 ('registro-cambios','Registro de cambios','registros','trazabilidad de un cambio'),
 ('fuentes-contraste','Procedencia y contraste de fuentes','procedencia','procedencia y coherencia del dato'),
 ('capacidad-datos','Volumen y capacidad','capacidad','capacidad y umbral de volumen'),
 ]),
 ('sistemas','Sistemas','sistemas',[
 ('redundancia-servicio','Redundancia de servicios','redundancia','dependencia de un único servicio'),
 ('arranque-configuracion','Arranque y configuración','arranque','reproducibilidad del arranque'),
 ('dependencia-nodo','Dependencias y nodos','dependencias','dependencia entre componentes'),
 ('actualizacion-sistema','Actualización y compatibilidad','actualizaciones','vigencia de la versión'),
 ('control-acceso','Permisos y control de acceso','acceso','ámbito necesario de acceso'),
 ('capacidad-sistema','Recursos y capacidad','capacidad','margen de recursos'),
 ]),
 ('monitorizacion','Monitorización','monitorizacion',[
 ('metricas-umbral','Métricas y umbrales','metricas','significado de una métrica'),
 ('alertas-silencios','Alertas y silencios','alertas','vigencia y alcance de una alerta'),
 ('retencion-registros','Retención de registros','retencion','periodo y calidad de los registros'),
 ('disponibilidad-servicio','Disponibilidad y comprobaciones','disponibilidad','disponibilidad del servicio'),
 ('observabilidad-panel','Observabilidad y paneles','observabilidad','vigencia del panel de observación'),
 ('anomalias-eventos','Eventos y anomalías','anomalias','anomalía y línea base'),
 ]),
 ('analisis_riesgos','Análisis de riesgos','riesgos',[
 ('control-riesgo','Controles de riesgo','control','pertinencia de un control'),
 ('impacto','Evaluación de impacto','evaluacion-impacto','alcance y actualización del impacto'),
 ('dependencia-critica','Dependencias críticas','dependencia-critica','criticidad de una dependencia'),
 ('continuidad-prueba','Continuidad y pruebas','continuidad','validación de la continuidad'),
 ('remediacion','Mitigación y remediación','remediacion','relación de la medida con la amenaza'),
 ('priorizacion','Priorización y riesgo residual','priorizacion','justificación de una prioridad'),
 ]),
]
steps=[
 ('observar','Observar','Describe qué sabes de {subject} según el enunciado, y qué no sabes todavía. ¿Qué datos mínimos necesitarías de {tool}?'),
 ('hipotesis','Formular hipótesis','Propón dos explicaciones plausibles sobre {subject}. Indica una predicción que permita distinguirlas sin alterar {tool}.'),
 ('evidencia','Localizar evidencia','Especifica qué registro, métrica o documento consultarías para evaluar {subject} en {tool}. Anota fecha, origen, alcance y limitaciones.'),
 ('contraste','Contrastar','Compara la evidencia disponible sobre {subject} con una fuente independiente. ¿Qué discrepancia cambiaría tu interpretación de {tool}?'),
 ('propuesta-reversible','Proponer una medida reversible','Formula una medida proporcionada para {subject} en un entorno de ejercicio con {tool}. Define prueba de éxito, autorización, impacto y plan de reversión.'),
 ('defender','Defender el caso','Expón tu conclusión sobre {subject}, sus incertidumbres, el papel de {tool} y las pruebas que la respaldan. ¿Qué evidencia te haría revisar la decisión?'),
]
out={'schema':'fox.formative-trees.v1','version':'1.0.0','scope':'Itinerarios didácticos conceptuales; no incidentes observados, ni evaluaciones de impacto reales. Las asociaciones por posición no implican causalidad ni una vulnerabilidad de la pieza Linux.','roots':[]}
assert len(alerts)==len(linux)==144
for di,(discipline,label,tag,themes) in enumerate(disciplines):
 d={'id':discipline,'label':label,'tag':tag,'themes':[]}
 for ti,(tid,name,tt,subject) in enumerate(themes):
  theme={'id':tid,'label':name,'tag':tt,'leaves':[]}
  for si,(sid,sl,question) in enumerate(steps):
   i=di*36+si*6+ti; a,l=alerts[i],linux[i]
   assert a['disciplina']==l['disciplina']==discipline
   tool=l['nombre'].rsplit(' (',1)[0]
   theme['leaves'].append({'id':f'{discipline}-{tid}-{sid}','step':sid,'stepLabel':sl,'order':si+1,'alert':{'code':a['codigo'],'title':a['titulo']},'maintenance':{'code':l['codigo'],'title':l['nombre']},'question':question.format(subject=subject,tool=tool)})
  d['themes'].append(theme)
 out['roots'].append(d)
out['dimensions']={'disciplines':4,'themesPerDiscipline':6,'stepsPerTheme':6,'learningPaths':144,'atlasReferences':288}
args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
