# RAG stacks, txtai with its own cached MiniLM 2026-12-13

> 16 queries on 12 documents: a quick, reproducible comparison, not a benchmark of general retrieval quality. Most queries are cross-lingual on purpose.

Retrieval set bilingual_retrieval@1: 12 documents, 16 queries, top_k 5, run 2026-12-13T09:27:03.503648+00:00

## RAG stacks (spec = stack:embedder)

| Embedder | Status | Hit@1 | Hit@3 | MRR | Recall@5 | Index s | s / query | Error |
|---|---|---|---|---|---|---|---|---|
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | PASS | 0.938 | 1.0 | 0.969 | 1.0 | 32.565 | 0.0184 |  |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | PASS | 0.938 | 1.0 | 0.969 | 1.0 | 1.016 | 0.0205 |  |

## By query direction

| Embedder | Direction | Hit@1 | Hit@3 | MRR |
|---|---|---|---|---|
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | en->en | 1.0 | 1.0 | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | en->pl | 0.833 | 1.0 | 0.917 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | pl->en | 1.0 | 1.0 | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | pl->pl | 1.0 | 1.0 | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | en->en | 1.0 | 1.0 | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | en->pl | 0.833 | 1.0 | 0.917 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | pl->en | 1.0 | 1.0 | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | pl->pl | 1.0 | 1.0 | 1.0 |

## Every query

| Embedder | Query | Direction | Text | Relevant | Retrieved (best first) | RR |
|---|---|---|---|---|---|---|
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, fx_en, helm_en, rates_pl, krakow_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, cpi_pl, rates_pl, whales_en, canberra_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, fx_en, cpi_pl, whales_en, netconf_en | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, whales_en, birds_pl, rates_pl, cpi_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, canberra_pl, rates_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | warsaw_en, krakow_pl, fx_en, canberra_pl, helm_en | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, yang_pl, helm_en, rates_pl, cpi_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, fx_en, warsaw_en, cpi_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, krakow_pl, rates_pl, warsaw_en, whales_en | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | fx_en, rates_pl, warsaw_en, krakow_pl, cpi_pl | 0.5 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, cats_en, warsaw_en, netconf_en, yang_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | krakow_pl, warsaw_en, fx_en, birds_pl, helm_en | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, helm_en, netconf_en, rates_pl, birds_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, rates_pl, fx_en, helm_en, yang_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, cats_en, birds_pl, canberra_pl, rates_pl | 1.0 |
| txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl, rates_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, fx_en, helm_en, rates_pl, krakow_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, cpi_pl, rates_pl, whales_en, canberra_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, fx_en, cpi_pl, whales_en, netconf_en | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, whales_en, birds_pl, rates_pl, cpi_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, canberra_pl, rates_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | warsaw_en, krakow_pl, fx_en, canberra_pl, helm_en | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, yang_pl, helm_en, rates_pl, cpi_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, fx_en, warsaw_en, cpi_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, krakow_pl, rates_pl, warsaw_en, whales_en | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | fx_en, rates_pl, warsaw_en, krakow_pl, cpi_pl | 0.5 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, cats_en, warsaw_en, netconf_en, yang_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | krakow_pl, warsaw_en, fx_en, birds_pl, helm_en | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, helm_en, netconf_en, rates_pl, birds_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, rates_pl, fx_en, helm_en, yang_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, cats_en, birds_pl, canberra_pl, rates_pl | 1.0 |
| native:st:paraphrase-multilingual-MiniLM-L12-v2 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl, rates_pl | 1.0 |
