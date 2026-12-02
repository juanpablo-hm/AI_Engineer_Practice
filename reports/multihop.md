# Preguntas de varios saltos

recall@5 sobre multihop_v1.jsonl (6 preguntas, embedder gemini)

| modo | recall@5 | completas |
|---|---|---|
| vector | 0.75 | 3/6 |
| hibrida | 1.00 | 6/6 |
| hibrida+rerank | 0.75 | 3/6 |

Fuentes esperadas que no llegaron al top-k:

| id | vector | hibrida | hibrida+rerank |
|---|---|---|---|
| m1 | — | — | — |
| m2 | — | — | runbooks/caida-pagos.md |
| m3 | runbooks/portal-proveedores.md | — | runbooks/portal-proveedores.md |
| m4 | — | — | — |
| m5 | runbooks/caida-pagos.md | — | runbooks/caida-pagos.md |
| m6 | politicas/guardias.md | — | — |

## El agente

| id | buscar_ticket | buscar_documentos | ¿correcta? |
|---|---|---|---|
| m1 | sí | 1 | sí: 15 días |
| m2 | sí | 1 | sí: menos de 1 hora |
| m3 | sí | 1 | sí: 6% (2% × 3 h) |
| m4 | sí | 4 | parcial: 10% sí, Guardia N2 no (contestó "Logística") |
| m5 | sí | 1 | sí: 5 años |
| m6 | no (sin ticket) | 3 | sí, reportando la contradicción entre docs |

## Qué falla con una búsqueda

El vector se pierde en runbooks ya que los ID per se no contienen significado semántico: T-1014 y T-1043 son lo mismo para embedding. Para esto mejor utilizar búsqueda léxica (BM25).

El rerank tira los runbooks porque califica cada chunk por separado: el runbook no responde la pregunta, solo conecta el ticket con el proveedor (es un "puente"), así que le pone calificación baja. En preguntas de varios saltos, el rerank estorba.

El Rerank cambió en diferentes corridas. Al inicio dio 4/6 la segunda vez 3/6 pese a tener mismas preguntas. Se debe al LLM por no ser determinista. 


## Qué resuelve el agente y por qué

Utiliza buscar_ticket como trigger y obtiene el nombre del proveedor desde data/tickets_db.json, evita el runbook y de aquí salta al contrato. Lo cual ayuda a resolver de una manera más directa y sin divagaciones.

En m4 metía términos en cada búsqueda relacionados a proveedores en lugar de prioridades: 
Escalamiento.md no menciona proveedores, solo prioridades; hizo 4 búsquedas, gastó 13.5k tokens contra ~5k de las demás y no encontró la Guardia N2

## Limitaciones

Se encontró una limitación en m6, dado que hay contradicción en cierta documentación, sin embargo el agente para resolverlo mostró ambos datos:
"reinicio-colas.md dice que Finanzas autoriza; guardias.md dice que la Guardia N2 también puede autorizarlo".

Las preguntas contienen palabras del contrato. 
Una búsqueda híbrida ayuda, ya que una pregunta más "seca" ¿el T-1043 ya incumplió? podría no ser resuelta de manera aceptable.