# Tamaño de chunk y umbral

Generado con `uv run scripts/compare_chunking.py` sobre `rag_v2.jsonl` con el embedder `gemini`. Las columnas `q…` son la distancia del primer hit de cada pregunta fuera del corpus; `peor dentro` es la mayor distancia del primer hit entre las preguntas del corpus.

| tamaño | chunks | hit@1 | hit@3 | hit@5 | peor dentro | q11 | q14 | q16 |
|---|---|---|---|---|---|---|---|---|
| 200 | 60 | 0.85 | 0.92 | 1.00 | 0.290 | 0.380 | 0.339 | 0.270 |
| 400 | 54 | 0.85 | 0.85 | 1.00 | 0.290 | 0.374 | 0.341 | 0.300 |
| 800 | 53 | 0.85 | 0.85 | 1.00 | 0.290 | 0.374 | 0.341 | 0.300 |

## Decisión

Tamaño por defecto: 200 tokens, con hit@5 1.00 (13/13) y hit@1 0.85 (11/13). Los otros: 400 → hit@5 1.00, hit@1 0.85; 800 → hit@5 1.00, hit@1 0.85. Regla: gana el mejor hit@5 (--rag manda 5 chunks al LLM); desempatan hit@1, hit@3 y el tamaño actual (400). UMBRAL: se queda en 0.6. La peor distancia dentro del corpus (0.290) no queda por debajo de la mejor fuera (0.270): la distancia sola no separa; esas preguntas las resuelve el LLM con encontrado=false.

## Notas

El umbbral actual 0.6 no filtra nada, las distancias con Gemini quedaron entre 0.27 y 0.38 incluyendo preguntas fuera del Corups. 
200 Solo ganó por una pregunta trampa q16, se observan resultados con márgenes muy cerrados