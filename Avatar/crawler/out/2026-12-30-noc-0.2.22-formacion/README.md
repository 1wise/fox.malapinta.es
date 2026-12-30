# FOX NOC 0.2.22 · Árboles formativos y nube común
**OpenMinds / 1wise · Maria · 30/12/2026.** Entrega candidata sobre 0.2.21, desde la rama estable `main`. No modifica el argumento del Laberinto, expedientes, tokens ni claves.

## Academia y orientación
Cuatro raíces (Datos, Sistemas, Monitorización, Análisis de riesgos); cada una despliega seis ramas temáticas, con seis pasos de lectura y práctica por rama: observar, hipótesis, evidencia, contraste, propuesta reversible y defensa del caso. El recorrido es opcional, no calificación, guion ni destino forzado. 144 itinerarios, exactamente 144 referencias de alertas y 144 de mantenimiento del Atlas conceptual de Avatar. El emparejamiento es pedagógico por posición: no acredita una vulnerabilidad en la tecnología de la ficha. El archivo `data/formative-trees-v1.json` se genera de forma determinista y valida todos los códigos; las fichas originales no se modifican.

## Nube compartida
Taxonomía 1.5.0 con 140 etiquetas controladas y reglas multilingües ampliadas, incluidos componentes Linux, conceptos de la cátedra, evidencias, CWE/CVSS y niveles de severidad explícitamente publicados. Se conserva el vocabulario Avatar y se añaden etiquetas originales FOX. Los cuatro conteos se mantienen separados: S (sindicado), H (histórico público), A (Atlas ficticio), B (biblioteca). Ausencia de fichas no equivale a ausencia de vulnerabilidad. Índices y etiquetas no otorgan permisos de reutilización.

Histórico: índice SQLite derivado y separado de los cuerpos de ficha y sus hashes. Se clasifica al ingresar cada lote y se reenumera el histórico anterior en tandas de 3.000 por minuto con un temporizador local independiente, sin consultas de red adicionales. La interfaz indica cobertura real del índice. El estado privado Debian permanece excluido de la publicación y del recuento público. Las fichas antiguas, evidencias y licencia original no se alteran. El archivo Git de hechos mantiene su esquema; los tags históricos derivados están accesibles en la API.

Navegación:
- `/noc-formacion.html`, `/noc-formacion.json` · itinerarios.
- `/noc-etiquetas.html`, `/noc-etiquetas.json` · nube común.
- `/noc-archivo.html?tag=integridad`, JSON equivalente · filtro histórico.
- Cada tema enlaza observatorio, archivo por etiqueta, lecturas con sus referencias y fichas Atlas. Los modelos conservan monomodel-assisted; no se disparan inferencias automáticamente.

## Instalación
Desde Camelot, aplicar exclusivamente sobre 0.2.21 confirmada. Los hashes protegen código/configuración de taxonomía. Ensaya la candidata en una copia, espera a que terminen las consultas de red en curso (no interrumpe una descarga), crea copia de código/vhosts, añade cuatro rutas HTTPS exactas por dominio y espera la recarga de Nginx. Comprueba los dos sitios y Reactiva temporizadores originales. Si una consulta dura más de cinco minutos, aborta sin modificar producción y permite repetir después. El primer lote de 3.000 etiquetas se genera localmente; el resto avanza con su temporizador local independiente, aun si el proveedor remoto está en pausa. Si falla, restaura código y Nginx y conserva todas las fuentes, tablas y datos.

148 pruebas unitarias y comprobación HTTP de las seis rutas en entorno de prueba. Producción pendiente de aplicar; los resultados se verificarán tras instalación. No hace falta una nueva rama Git ni cambiar el publicador de datos.
