# ¿Búsqueda o grafo? Regla base (reto de la Clase 8)

`uv run scripts/eval_router.py [--k 3]` · golden `router_v1.jsonl` (26 preguntas: 23 búsqueda, 3 grafo)

**Regla:** grafo si la pregunta nombra un ticket **y** dice "proveedor" o "contrato"; si no, búsqueda.
Acierta la fuente en 25/26.

| política    | recall@5   | recall@3 |
|---|---|---|
| regla     | 1.00      | 0.98        |
| siempre hibrida | 1.0 | 0.94        |
| siempre grafo |  0.62 | 0.60        |
 
## Lectura
- Con k=5 empata en 1.00:  
Al tener 5 resultados , híbrida alcanza a juntar todo por las posiciones bajas. El router no aporta con un K holgado
- Con k=3 la regla gana (0.98 vs 0.94):
El grafo trae dos documentos en lugar de uno, son menos chunks y mayor cobertura gracias al grafo. Esto por un contexto chico.
- Siempre grafo, resultados muy bajos, 0.60–0.62:
El grafo no tiene por donde iniciar al no haber ticket o entidad

## Dónde falla la regla
- **m2** La regla la manda a grafo  y la etiqueta dice búsqueda
Es un fallo barato, con k=3 ambos modos traen sus 2 documentos
- **Falsos negativos posibles:**  La pregunta no contiene proveedor ni contrato y es mandada a búsqueda por estas razones, este es un error caro pues se pierde un documento porque el proveedor sólo viene en tickets_db.json y no aparece en ningún documento Ejemplo: "¿qué descuento aplica si la ruta del T-1009 se retrasa?"
También hay falsos positivos, ejemplo cuando queremos un runbook pero aal contener un ticket y la palabra "proveedor", se envía al grafo en vez de a búsqueda» (ahí falta la palabra clave, y la regla no manda «a proveedores» sino al grafo)
Ejemplo: 
«En el T-1003, ¿qué dice el proveedor sobre el runbook?» → grafo. 
- **m6** Las fuentes no resuelven a la pregunta. La pregunta necesita dos documentos pero no contiene el ticket ni el nombre del proveedor, se va a búsqueda pero queda incompleta y no se resuelve. 
- **Fragilidad:** son palabras clave; si alguien escribe "la empresa que nos da el servicio",
la regla no lo ve. Son palabras y oraciones que son sinónimos, los cuales generan confusión y se escapan. 

## Siguiente paso
En la Clase 9 la regla se reemplaza por un router con el LLM en `knowledge/router.py`, que entiende
la intención y no solo palabras sueltas, y además decide cuándo consultar la memoria.