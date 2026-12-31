<?xml version='1.0' encoding='utf-8'?>
<map version="1.0.1">
  <node ID="fox-catedra" TEXT="FOX · Cátedra | Plano v1">
    <richcontent TYPE="NOTE">
      <html>
        <head />
        <body>
          <p>La orientación indica preferencias y posibilidades de práctica, no una identidad ni una clasificación de las personas. Todos necesitan una base en las cuatro disciplinas; profundizar en la propia y explorar la complementaria son recomendaciones, no sanciones.</p>
          <p>La comunicación técnica es una obligación funcional, no una obligación de ser extrovertido. Se puede demostrar mediante bitácora escrita, revisión asíncrona, conversación individual o exposición voluntaria, con el mismo criterio de calidad. Respetar la soledad elegida y ofrecer apoyo si alguien expresa malestar; no inferir diagnósticos o aptitud laboral a partir del juego.</p>
          <p>Observar: Separar hechos, interpretaciones y lo que falta conocer.</p>
          <p>Verificar: Contrastar fuentes, comprobar trazabilidad y documentar incertidumbre.</p>
          <p>Operar: Actuar con autorización, mínimo privilegio y procedimientos reversibles.</p>
          <p>Evaluar: Considerar impacto, alternativas, dependencias y riesgo residual.</p>
          <p>Comunicar: Dejar constancia comprensible, pedir ayuda cuando haga falta y aceptar revisión.</p>
          <p>Cuidar: Respetar ritmos, accesibilidad, privacidad y límites propios y ajenos.</p>
          <p>Inspiración conceptual: C. G. Jung, Tipos psicológicos (1921), cuatro funciones y dos actitudes. Los dos ejes de FOX son una construcción pedagógica propia, no una equivalencia de tipos ni un instrumento psicométrico validado.</p>
          <p>Disposición del plano: Datos norte, Sistemas este, Monitorización sur, Análisis de riesgos oeste. Los itinerarios completos se conservan en fox-catedra-map-v1.json; cada rama enlaza al dossier vivo.</p>
        </body>
      </html>
    </richcontent>
    <node ID="discipline-datos" TEXT="N · Datos" COLOR="#15865a" POSITION="right">
      <richcontent TYPE="NOTE">
        <html>
          <head />
          <body>
            <p>Precisión y estructura</p>
            <p>Curiosidad analítica, paciencia, orden y gusto por comprobar.</p>
            <p>Convertir una señal cambiante en evidencia sin exigir que todo esté completo.</p>
          </body>
        </html>
      </richcontent>
      <arrowlink DESTINATION="discipline-monitorizacion" ENDARROW="Default" STARTARROW="None" />
      <node ID="theme-integridad-copia" TEXT="Integridad y comprobación de copias" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&amp;theme=integridad-copia#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Verificar la integridad antes de confiar en una copia.</p>
              <p>Potenciar: Rigor y atención al detalle.</p>
              <p>Complemento: Observar cuándo cambia el estado de la copia o falla una comprobación.</p>
              <p>Pregunta: ¿Qué dato o comprobación permite distinguir una copia íntegra de una copia solamente disponible?</p>
              <p>Etiquetas: integridad, integridad, respaldo, rsync, sistemas-archivos, cifrado</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-respaldo-datos" TEXT="Respaldo y recuperación" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&amp;theme=respaldo-datos#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Demostrar que la recuperación es posible con una prueba autorizada.</p>
              <p>Potenciar: Método y previsión.</p>
              <p>Complemento: Vigilar actualidad, fallos y tiempos reales de recuperación.</p>
              <p>Pregunta: ¿Cómo se acreditaría que una restauración recupera el estado previsto, sin tocar producción?</p>
              <p>Etiquetas: respaldo, respaldo, restauracion, rsync, continuidad, sistemas-archivos</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-esquemas-datos" TEXT="Esquemas y cambios" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&amp;theme=esquemas-datos#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Documentar reglas y compatibilidad antes de modificar un esquema.</p>
              <p>Potenciar: Orden y abstracción.</p>
              <p>Complemento: Detectar señales de deriva y errores tras el cambio.</p>
              <p>Pregunta: ¿Qué versión, esquema o dependencia cambia y qué comprobación conserva la compatibilidad?</p>
              <p>Etiquetas: esquemas-datos, esquemas-datos, bases-de-datos, postgresql, mariadb, mysql, mongodb</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-registro-cambios" TEXT="Registro de cambios" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&amp;theme=registro-cambios#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Registrar qué cambió, cuándo y con qué evidencia.</p>
              <p>Potenciar: Constancia documental.</p>
              <p>Complemento: Correlacionar el registro con señales temporales independientes.</p>
              <p>Pregunta: ¿Qué fecha corresponde a publicación, modificación, observación y corte; qué eventos siguen sin evidencia?</p>
              <p>Etiquetas: registros, registros, journald, auditd, retencion, actualizaciones</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-fuentes-contraste" TEXT="Procedencia y contraste de fuentes" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&amp;theme=fuentes-contraste#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Atribuir fuentes y explicitar discrepancias.</p>
              <p>Potenciar: Escepticismo constructivo.</p>
              <p>Complemento: Revisar señales nuevas aun cuando contradigan la hipótesis.</p>
              <p>Pregunta: ¿Qué dice cada editor y qué relación exacta hay entre CVE, CWE, CVSS (versión, emisor, rol) y los gestores de incidencias? ¿Qué falta?</p>
              <p>Etiquetas: procedencia, cve, cwe, cvss, referencia, licencias</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-capacidad-datos" TEXT="Volumen y capacidad" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=datos&amp;theme=capacidad-datos#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Medir volumen y límites sin ocultar incertidumbre.</p>
              <p>Potenciar: Capacidad de cuantificación.</p>
              <p>Complemento: Relacionar crecimiento con tendencias y alertas observadas.</p>
              <p>Pregunta: ¿Qué medida de capacidad es pertinente y cómo se verifica sin saturar el servicio?</p>
              <p>Etiquetas: capacidad, capacidad, metricas, sistemas-archivos, bases-de-datos, retencion</p>
            </body>
          </html>
        </richcontent>
      </node>
    </node>
    <node ID="discipline-sistemas" TEXT="E · Sistemas" COLOR="#a16a00" POSITION="right">
      <richcontent TYPE="NOTE">
        <html>
          <head />
          <body>
            <p>Construcción y continuidad</p>
            <p>Iniciativa práctica, perseverancia, organización y deseo de resolver.</p>
            <p>Antes de actuar, estimar consecuencias y acordar condiciones de reversión.</p>
          </body>
        </html>
      </richcontent>
      <arrowlink DESTINATION="discipline-analisis_riesgos" ENDARROW="Default" STARTARROW="None" />
      <node ID="theme-redundancia-servicio" TEXT="Redundancia de servicios" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&amp;theme=redundancia-servicio#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Comprobar una conmutación segura y su retorno.</p>
              <p>Potenciar: Diseño práctico y perseverancia.</p>
              <p>Complemento: Evaluar fallos comunes, dependencia y coste del control.</p>
              <p>Pregunta: ¿Qué componente podría fallar y qué comprobación distingue una réplica disponible de una recuperación probada?</p>
              <p>Etiquetas: redundancia, redundancia, continuidad, disponibilidad, virtualizacion, kubernetes</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-arranque-configuracion" TEXT="Arranque y configuración" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&amp;theme=arranque-configuracion#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Conservar una configuración reproducible y una vía de recuperación.</p>
              <p>Potenciar: Disciplina y resolución.</p>
              <p>Complemento: Valorar impacto de cambios y establecer criterio de reversión.</p>
              <p>Pregunta: ¿Qué dependencia o configuración documenta la alerta y cómo se comprobaría en un entorno de ensayo?</p>
              <p>Etiquetas: arranque, arranque, grub, systemd, configuracion, kernel</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-dependencia-nodo" TEXT="Dependencias y nodos" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&amp;theme=dependencia-nodo#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Identificar dependencias y probar las necesarias en entorno autorizado.</p>
              <p>Potenciar: Pensamiento estructural.</p>
              <p>Complemento: Distinguir dependencias críticas y consecuencias de su pérdida.</p>
              <p>Pregunta: ¿Qué dependencia queda afectada y cómo se identifica la versión realmente instalada?</p>
              <p>Etiquetas: dependencias, dependencias, supply-chain, contenedores, kubernetes, paquetes, firmware, inventario</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-actualizacion-sistema" TEXT="Actualización y compatibilidad" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&amp;theme=actualizacion-sistema#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Verificar compatibilidad y preparar restauración antes de actualizar.</p>
              <p>Potenciar: Iniciativa y mantenimiento.</p>
              <p>Complemento: Priorizar según exposición, impacto y riesgo residual.</p>
              <p>Pregunta: ¿Qué distribución, release, build y versión están afectados o corregidos? ¿Qué prueba distingue el estado FIXED de un parche instalado?</p>
              <p>Etiquetas: actualizaciones, actualizaciones, gestion-parches, paquetes, kernel, glibc</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-control-acceso" TEXT="Permisos y control de acceso" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&amp;theme=control-acceso#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Respetar autorización y mínimo privilegio.</p>
              <p>Potenciar: Responsabilidad operativa.</p>
              <p>Complemento: Valorar amenaza, necesidad del permiso y evidencia de revisión.</p>
              <p>Pregunta: ¿Qué límite de autorización se describe y qué evidencias acreditarían los permisos mínimos?</p>
              <p>Etiquetas: acceso, acceso, autenticacion, identidad, sudo, pam, selinux, openssh, directorio, certificados</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-capacidad-sistema" TEXT="Recursos y capacidad" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=sistemas&amp;theme=capacidad-sistema#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Dimensionar y comprobar recursos con medidas reproducibles.</p>
              <p>Potenciar: Pragmatismo y planificación.</p>
              <p>Complemento: Considerar coste, continuidad y escenarios de saturación.</p>
              <p>Pregunta: ¿Qué recursos deben medirse antes de intervenir y qué riesgo introduce un cambio?</p>
              <p>Etiquetas: capacidad, capacidad, metricas, virtualizacion, contenedores, hardware, embedded, edge-ai</p>
            </body>
          </html>
        </richcontent>
      </node>
    </node>
    <node ID="discipline-monitorizacion" TEXT="S · Monitorización" COLOR="#10789e" POSITION="left">
      <richcontent TYPE="NOTE">
        <html>
          <head />
          <body>
            <p>Atención y variación</p>
            <p>Observación, sensibilidad al contexto, vigilancia y flexibilidad.</p>
            <p>Transformar una impresión o secuencia temporal en datos reproducibles.</p>
          </body>
        </html>
      </richcontent>
      <arrowlink DESTINATION="discipline-datos" ENDARROW="Default" STARTARROW="None" />
      <node ID="theme-metricas-umbral" TEXT="Métricas y umbrales" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&amp;theme=metricas-umbral#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Justificar una métrica y su umbral con datos.</p>
              <p>Potenciar: Atención a patrones.</p>
              <p>Complemento: Verificar unidades, muestras y errores de medición.</p>
              <p>Pregunta: ¿Qué métrica y periodo permiten distinguir un umbral útil de ruido?</p>
              <p>Etiquetas: metricas, metricas, prometheus, observabilidad, capacidad</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-alertas-silencios" TEXT="Alertas y silencios" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&amp;theme=alertas-silencios#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: No confundir ausencia de alerta con ausencia de problema.</p>
              <p>Potenciar: Curiosidad y vigilancia.</p>
              <p>Complemento: Comprobar procedencia, cobertura y calidad de los registros.</p>
              <p>Pregunta: ¿Qué alerta tiene origen verificable, qué referencias son duplicadas y cuándo hay que contrastar antes de actuar?</p>
              <p>Etiquetas: alertas, observabilidad, anomalias, fail2ban, journald, prometheus</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-retencion-registros" TEXT="Retención de registros" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&amp;theme=retencion-registros#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Acordar retención proporcional y acceso autorizado.</p>
              <p>Potenciar: Memoria contextual.</p>
              <p>Complemento: Validar integridad, fechas y límites de la evidencia.</p>
              <p>Pregunta: ¿Qué registro sería necesario preservar y qué plazo o derecho limita su conservación?</p>
              <p>Etiquetas: retencion, retencion, registros, journald, auditd, privacidad</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-disponibilidad-servicio" TEXT="Disponibilidad y comprobaciones" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&amp;theme=disponibilidad-servicio#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Comprobar disponibilidad desde observaciones independientes.</p>
              <p>Potenciar: Constancia y capacidad de reacción.</p>
              <p>Complemento: Documentar la evidencia y distinguir medición de inferencia.</p>
              <p>Pregunta: ¿Qué señales permiten distinguir indisponibilidad real, degradación y falsa alarma?</p>
              <p>Etiquetas: disponibilidad, disponibilidad, continuidad, denegacion-servicio, redundancia</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-observabilidad-panel" TEXT="Observabilidad y paneles" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&amp;theme=observabilidad-panel#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Relacionar cada indicador con una pregunta verificable.</p>
              <p>Potenciar: Visión de patrones y síntesis.</p>
              <p>Complemento: Definir datos, unidades y procedencia de los indicadores.</p>
              <p>Pregunta: ¿Qué panel o indicador resume los hechos sin sustituir las fuentes originales?</p>
              <p>Etiquetas: observabilidad, observabilidad, metricas, prometheus, journald</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-anomalias-eventos" TEXT="Eventos y anomalías" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=monitorizacion&amp;theme=anomalias-eventos#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Contrastar la anomalía antes de atribuir una causa.</p>
              <p>Potenciar: Sensibilidad al cambio.</p>
              <p>Complemento: Construir una hipótesis verificable y conservar muestras pertinentes.</p>
              <p>Pregunta: ¿Qué observación es anómala y qué evidencia independiente permitiría contrastar la hipótesis?</p>
              <p>Etiquetas: anomalias, anomalias, registros, auditd, fail2ban, observabilidad</p>
            </body>
          </html>
        </richcontent>
      </node>
    </node>
    <node ID="discipline-analisis_riesgos" TEXT="O · Análisis de riesgos" COLOR="#ad3838" POSITION="left">
      <richcontent TYPE="NOTE">
        <html>
          <head />
          <body>
            <p>Anticipación y criterio</p>
            <p>Prudencia, visión de conjunto, imaginación de escenarios y deliberación.</p>
            <p>Convertir recomendaciones en pruebas, controles y soluciones realizables.</p>
          </body>
        </html>
      </richcontent>
      <arrowlink DESTINATION="discipline-sistemas" ENDARROW="Default" STARTARROW="None" />
      <node ID="theme-control-riesgo" TEXT="Controles de riesgo" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&amp;theme=control-riesgo#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Justificar necesidad, alcance y eficacia del control.</p>
              <p>Potenciar: Prudencia y evaluación.</p>
              <p>Complemento: Ensayar el control en un entorno autorizado y reproducible.</p>
              <p>Pregunta: ¿Qué control reduce el riesgo documentado sin atribuir automáticamente un incidente local?</p>
              <p>Etiquetas: control, control, acceso, autenticacion, selinux, cifrado, nftables, openssl, wireguard, privacidad, identidad, certificados</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-impacto" TEXT="Evaluación de impacto" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&amp;theme=impacto#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Distinguir impacto posible, observado y desconocido.</p>
              <p>Potenciar: Visión de consecuencias.</p>
              <p>Complemento: Traducir supuestos en comprobaciones operativas.</p>
              <p>Pregunta: ¿Qué escala CVSS, versión, emisor y rol publica la fuente? ¿Qué contexto adicional falta para evaluar exposición e impacto propios?</p>
              <p>Etiquetas: evaluacion-impacto, evaluacion-impacto, cvss, cwe, confidencialidad, disponibilidad</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-dependencia-critica" TEXT="Dependencias críticas" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&amp;theme=dependencia-critica#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Identificar criterios de criticidad y alternativas.</p>
              <p>Potenciar: Visión de conjunto.</p>
              <p>Complemento: Verificar el inventario y la recuperación de dependencias.</p>
              <p>Pregunta: ¿Qué dependencia crítica está documentada y qué evidencia falta para priorizarla?</p>
              <p>Etiquetas: dependencia-critica, dependencia-critica, supply-chain, dependencias, kernel, firmware</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-continuidad-prueba" TEXT="Continuidad y pruebas" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&amp;theme=continuidad-prueba#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Definir una prueba de continuidad y sus criterios de éxito.</p>
              <p>Potenciar: Previsión y responsabilidad.</p>
              <p>Complemento: Ejecutar o simular una restauración y registrar resultados.</p>
              <p>Pregunta: ¿Qué resultado verificaría continuidad y cómo se conservaría un punto de recuperación?</p>
              <p>Etiquetas: continuidad, continuidad, restauracion, respaldo, redundancia</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-remediacion" TEXT="Mitigación y remediación" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&amp;theme=remediacion#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Comparar alternativas, efectos y riesgo residual.</p>
              <p>Potenciar: Deliberación y priorización.</p>
              <p>Complemento: Probar la solución, su compatibilidad y reversibilidad.</p>
              <p>Pregunta: ¿Qué medida recomienda la fuente y qué prueba reversible permite evaluar su aplicabilidad?</p>
              <p>Etiquetas: remediacion, remediacion, gestion-parches, actualizaciones, criptoagilidad, PostQuantum, certbot</p>
            </body>
          </html>
        </richcontent>
      </node>
      <node ID="theme-priorizacion" TEXT="Priorización y riesgo residual" LINK="https://fox.ask-jeeves.pro/noc-formacion.html?discipline=analisis_riesgos&amp;theme=priorizacion#dossier">
        <richcontent TYPE="NOTE">
          <html>
            <head />
            <body>
              <p>Obligación: Explicitar criterios de decisión e incertidumbres.</p>
              <p>Potenciar: Criterio y capacidad de síntesis.</p>
              <p>Complemento: Convertir prioridades en un plan realizable y verificable.</p>
              <p>Pregunta: ¿Cómo se justifica la prioridad contrastando KEV, CVSS, versiones afectadas y exposición comprobada, sin sumar referencias como incidentes?</p>
              <p>Etiquetas: priorizacion, priorizacion, cvss, cisa-kev, evaluacion-impacto, PostQuantum, HNDL</p>
            </body>
          </html>
        </richcontent>
      </node>
    </node>
  </node>
</map>