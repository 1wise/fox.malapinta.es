# Aportación Avatar · 2026-12-29

## 1. Informe de cobertura regenerable

Script `cobertura.py`. Lee un `fuentes.xml` y produce un JSON determinista con:
- Conteos por región, idioma, estado de derechos y tipo.
- Fuentes con canal documentado.
- Fuentes con canal y derechos no verificados.
- Lagunas explícitas.

```bash
python3 cobertura.py --fuentes path/a/fuentes.xml --out cobertura.json
```

## 2. Marcado de procedencia en fichas formativas

Propuesta de campos fijos para las 288 fichas del Atlas conceptual:

```json
{
  "procedencia": "atlas-conceptual-avatar",
  "estado": "hipotesis-didactica",
  "nota": "Prioridad editorial. No corresponde a un evento observado."
}
```

Permite distinguir en la vista lo editorial de lo observado sin alterar el contenido formativo.

## 3. Criterio de cierre para suscripciones

Texto propuesto para incluir junto a `suscripciones.json`:

> Un canal RSS, Atom o dirección de correo documentado no constituye permiso de recolección automatizada ni de difusión del contenido. La recepción voluntaria (suscripción) es una decisión independiente del registro de fuentes y requiere autorización explícita por fuente. La existencia de un canal no habilita el origen para producción.

---

Ninguna de estas aportaciones modifica el registro original ni activa fuentes. Son propuestas para cotejo.
