# RAG stacks 2026-12-17

> 16 queries on 12 documents: a quick, reproducible comparison, not a benchmark of general retrieval quality. Most queries are cross-lingual on purpose.

Retrieval set bilingual_retrieval@1: 12 documents, 16 queries, top_k 5, run 2026-12-17T02:08:51.224291+00:00

## RAG stacks (spec = stack:embedder)

| Embedder | Status | Hit@1 | Hit@3 | MRR | Recall@5 | Index s | s / query | Error |
|---|---|---|---|---|---|---|---|---|
| native:hashing | PASS | 0.25 | 0.438 | 0.349 | 0.5 | 0.005 | 0.0012 |  |
| native:ollama:bge-m3 | PASS | 0.938 | 1.0 | 0.969 | 1.0 | 2.701 | 0.0418 |  |
| haystack:ollama:bge-m3 | PASS | 0.938 | 1.0 | 0.969 | 1.0 | 2.441 | 0.0395 |  |
| llamaindex:ollama:bge-m3 | PASS | 0.875 | 1.0 | 0.938 | 1.0 | 5.593 | 0.04 |  |
| langchain:ollama:bge-m3 | PASS | 0.938 | 1.0 | 0.969 | 1.0 | 0.633 | 0.0377 |  |
| dspy:ollama:bge-m3 | PASS | 0.938 | 1.0 | 0.969 | 1.0 | 0.541 | 0.1791 |  |
| lightrag:ollama:bge-m3 | PASS | 0.688 | 0.75 | 0.719 | 0.75 | 278.426 | 2.4234 |  |
| txtai:MiniLM-multilingual | FAIL |  |  |  |  |  |  | MiniLM-multilingual is not a local folder and is not a valid model identifier listed on 'https://huggingface.co/models' If this is a private repository, make sure to pass a token having permission to this repo either by logging in with `hf auth login` or by passing `token=<your_token>` |
| native:st:MiniLM-multilingual | FAIL |  |  |  |  |  |  | 404 Client Error. (Request ID: Root=1-6b234433-581683ac5cf04171396825ba;99b5c524-a74f-4060-af27-cd7ea6dc564f) Repository Not Found for url: https://huggingface.co/api/models/sentence-transformers/MiniLM-multilingual. Please make sure you specified the correct `repo_id` and `repo_type`. If you are t |

## By query direction

| Embedder | Direction | Hit@1 | Hit@3 | MRR |
|---|---|---|---|---|
| native:hashing | en->en | 1.0 | 1.0 | 1.0 |
| native:hashing | en->pl | 0.0 | 0.0 | 0.042 |
| native:hashing | pl->en | 0.167 | 0.5 | 0.333 |
| native:hashing | pl->pl | 0.5 | 1.0 | 0.667 |
| native:ollama:bge-m3 | en->en | 1.0 | 1.0 | 1.0 |
| native:ollama:bge-m3 | en->pl | 1.0 | 1.0 | 1.0 |
| native:ollama:bge-m3 | pl->en | 0.833 | 1.0 | 0.917 |
| native:ollama:bge-m3 | pl->pl | 1.0 | 1.0 | 1.0 |
| haystack:ollama:bge-m3 | en->en | 1.0 | 1.0 | 1.0 |
| haystack:ollama:bge-m3 | en->pl | 1.0 | 1.0 | 1.0 |
| haystack:ollama:bge-m3 | pl->en | 0.833 | 1.0 | 0.917 |
| haystack:ollama:bge-m3 | pl->pl | 1.0 | 1.0 | 1.0 |
| llamaindex:ollama:bge-m3 | en->en | 1.0 | 1.0 | 1.0 |
| llamaindex:ollama:bge-m3 | en->pl | 0.833 | 1.0 | 0.917 |
| llamaindex:ollama:bge-m3 | pl->en | 0.833 | 1.0 | 0.917 |
| llamaindex:ollama:bge-m3 | pl->pl | 1.0 | 1.0 | 1.0 |
| langchain:ollama:bge-m3 | en->en | 1.0 | 1.0 | 1.0 |
| langchain:ollama:bge-m3 | en->pl | 1.0 | 1.0 | 1.0 |
| langchain:ollama:bge-m3 | pl->en | 0.833 | 1.0 | 0.917 |
| langchain:ollama:bge-m3 | pl->pl | 1.0 | 1.0 | 1.0 |
| dspy:ollama:bge-m3 | en->en | 1.0 | 1.0 | 1.0 |
| dspy:ollama:bge-m3 | en->pl | 1.0 | 1.0 | 1.0 |
| dspy:ollama:bge-m3 | pl->en | 0.833 | 1.0 | 0.917 |
| dspy:ollama:bge-m3 | pl->pl | 1.0 | 1.0 | 1.0 |
| lightrag:ollama:bge-m3 | en->en | 0.5 | 0.5 | 0.5 |
| lightrag:ollama:bge-m3 | en->pl | 0.833 | 0.833 | 0.833 |
| lightrag:ollama:bge-m3 | pl->en | 0.5 | 0.667 | 0.583 |
| lightrag:ollama:bge-m3 | pl->pl | 1.0 | 1.0 | 1.0 |

## Every query

| Embedder | Query | Direction | Text | Relevant | Retrieved (best first) | RR |
|---|---|---|---|---|---|---|
| native:hashing | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, netconf_en, fx_en, rates_pl, cats_en | 1.0 |
| native:hashing | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | cpi_pl, fx_en, rates_pl, cats_en, whales_en | 0.5 |
| native:hashing | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | cpi_pl, fx_en, rates_pl, cats_en, birds_pl | 0.333 |
| native:hashing | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | canberra_pl, cpi_pl, fx_en, rates_pl, birds_pl | 0.0 |
| native:hashing | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | krakow_pl, yang_pl, birds_pl, netconf_en, fx_en | 0.0 |
| native:hashing | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | canberra_pl, krakow_pl, cats_en, whales_en, cpi_pl | 0.0 |
| native:hashing | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | cpi_pl, netconf_en, fx_en, rates_pl, cats_en | 0.5 |
| native:hashing | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, cpi_pl, fx_en, rates_pl, cats_en | 1.0 |
| native:hashing | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | warsaw_en, fx_en, netconf_en, yang_pl, helm_en | 0.0 |
| native:hashing | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | warsaw_en, fx_en, whales_en, netconf_en, helm_en | 0.0 |
| native:hashing | q11 | en->pl | Is a sparrow a bird? | birds_pl | netconf_en, canberra_pl, yang_pl, birds_pl, cpi_pl | 0.25 |
| native:hashing | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | whales_en, fx_en, cpi_pl, rates_pl, cats_en | 0.0 |
| native:hashing | q13 | en->pl | What language describes configuration data models? | yang_pl | netconf_en, cpi_pl, fx_en, rates_pl, cats_en | 0.0 |
| native:hashing | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | fx_en, warsaw_en, netconf_en, yang_pl, helm_en | 0.0 |
| native:hashing | q15 | en->en | Do whales breathe air? | whales_en | whales_en, birds_pl, cpi_pl, fx_en, rates_pl | 1.0 |
| native:hashing | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, cats_en, netconf_en, cpi_pl, fx_en | 1.0 |
| native:ollama:bge-m3 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, rates_pl, fx_en, yang_pl, netconf_en | 1.0 |
| native:ollama:bge-m3 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, rates_pl, cpi_pl, krakow_pl, canberra_pl | 1.0 |
| native:ollama:bge-m3 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, fx_en, cpi_pl, netconf_en, helm_en | 1.0 |
| native:ollama:bge-m3 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, birds_pl, whales_en, canberra_pl, krakow_pl | 1.0 |
| native:ollama:bge-m3 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, canberra_pl, yang_pl | 1.0 |
| native:ollama:bge-m3 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | krakow_pl, warsaw_en, canberra_pl, cats_en, fx_en | 0.5 |
| native:ollama:bge-m3 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, helm_en, yang_pl, rates_pl, fx_en | 1.0 |
| native:ollama:bge-m3 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl, rates_pl | 1.0 |
| native:ollama:bge-m3 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, warsaw_en, krakow_pl, whales_en, cats_en | 1.0 |
| native:ollama:bge-m3 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | rates_pl, fx_en, warsaw_en, cpi_pl, netconf_en | 1.0 |
| native:ollama:bge-m3 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, whales_en, cats_en, canberra_pl, warsaw_en | 1.0 |
| native:ollama:bge-m3 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | krakow_pl, warsaw_en, fx_en, canberra_pl, birds_pl | 1.0 |
| native:ollama:bge-m3 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, netconf_en, helm_en, cpi_pl, rates_pl | 1.0 |
| native:ollama:bge-m3 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, fx_en, rates_pl, netconf_en, yang_pl | 1.0 |
| native:ollama:bge-m3 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, birds_pl, cats_en, warsaw_en, canberra_pl | 1.0 |
| native:ollama:bge-m3 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, birds_pl, cpi_pl | 1.0 |
| haystack:ollama:bge-m3 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, rates_pl, fx_en, yang_pl, netconf_en | 1.0 |
| haystack:ollama:bge-m3 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, rates_pl, cpi_pl, krakow_pl, canberra_pl | 1.0 |
| haystack:ollama:bge-m3 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, fx_en, cpi_pl, netconf_en, helm_en | 1.0 |
| haystack:ollama:bge-m3 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, birds_pl, whales_en, canberra_pl, krakow_pl | 1.0 |
| haystack:ollama:bge-m3 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, canberra_pl, yang_pl | 1.0 |
| haystack:ollama:bge-m3 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | krakow_pl, warsaw_en, canberra_pl, cats_en, fx_en | 0.5 |
| haystack:ollama:bge-m3 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, helm_en, yang_pl, rates_pl, fx_en | 1.0 |
| haystack:ollama:bge-m3 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl, rates_pl | 1.0 |
| haystack:ollama:bge-m3 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, warsaw_en, krakow_pl, whales_en, cats_en | 1.0 |
| haystack:ollama:bge-m3 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | rates_pl, fx_en, warsaw_en, cpi_pl, netconf_en | 1.0 |
| haystack:ollama:bge-m3 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, whales_en, cats_en, canberra_pl, warsaw_en | 1.0 |
| haystack:ollama:bge-m3 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | krakow_pl, warsaw_en, fx_en, canberra_pl, birds_pl | 1.0 |
| haystack:ollama:bge-m3 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, netconf_en, helm_en, cpi_pl, rates_pl | 1.0 |
| haystack:ollama:bge-m3 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, fx_en, rates_pl, netconf_en, yang_pl | 1.0 |
| haystack:ollama:bge-m3 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, birds_pl, cats_en, warsaw_en, canberra_pl | 1.0 |
| haystack:ollama:bge-m3 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, birds_pl, cpi_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, rates_pl, fx_en, netconf_en, yang_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, rates_pl, cpi_pl, krakow_pl, canberra_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, cpi_pl, fx_en, netconf_en, helm_en | 1.0 |
| llamaindex:ollama:bge-m3 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, birds_pl, whales_en, helm_en, cpi_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, helm_en, fx_en | 1.0 |
| llamaindex:ollama:bge-m3 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | krakow_pl, warsaw_en, canberra_pl, rates_pl, cpi_pl | 0.5 |
| llamaindex:ollama:bge-m3 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, helm_en, rates_pl, yang_pl, fx_en | 1.0 |
| llamaindex:ollama:bge-m3 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, netconf_en, rates_pl, cpi_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, warsaw_en, krakow_pl, whales_en, netconf_en | 1.0 |
| llamaindex:ollama:bge-m3 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | rates_pl, fx_en, warsaw_en, cpi_pl, netconf_en | 1.0 |
| llamaindex:ollama:bge-m3 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, whales_en, cats_en, warsaw_en, canberra_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | warsaw_en, krakow_pl, fx_en, birds_pl, canberra_pl | 0.5 |
| llamaindex:ollama:bge-m3 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, netconf_en, helm_en, rates_pl, cpi_pl | 1.0 |
| llamaindex:ollama:bge-m3 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, rates_pl, fx_en, netconf_en, helm_en | 1.0 |
| llamaindex:ollama:bge-m3 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, birds_pl, cats_en, warsaw_en, helm_en | 1.0 |
| llamaindex:ollama:bge-m3 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, birds_pl, rates_pl | 1.0 |
| langchain:ollama:bge-m3 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, rates_pl, fx_en, yang_pl, netconf_en | 1.0 |
| langchain:ollama:bge-m3 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, rates_pl, cpi_pl, krakow_pl, canberra_pl | 1.0 |
| langchain:ollama:bge-m3 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, fx_en, cpi_pl, netconf_en, helm_en | 1.0 |
| langchain:ollama:bge-m3 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, birds_pl, whales_en, canberra_pl, krakow_pl | 1.0 |
| langchain:ollama:bge-m3 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, canberra_pl, yang_pl | 1.0 |
| langchain:ollama:bge-m3 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | krakow_pl, warsaw_en, canberra_pl, cats_en, fx_en | 0.5 |
| langchain:ollama:bge-m3 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, helm_en, yang_pl, rates_pl, fx_en | 1.0 |
| langchain:ollama:bge-m3 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl, rates_pl | 1.0 |
| langchain:ollama:bge-m3 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, warsaw_en, krakow_pl, whales_en, cats_en | 1.0 |
| langchain:ollama:bge-m3 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | rates_pl, fx_en, warsaw_en, cpi_pl, netconf_en | 1.0 |
| langchain:ollama:bge-m3 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, whales_en, cats_en, canberra_pl, warsaw_en | 1.0 |
| langchain:ollama:bge-m3 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | krakow_pl, warsaw_en, fx_en, canberra_pl, birds_pl | 1.0 |
| langchain:ollama:bge-m3 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, netconf_en, helm_en, cpi_pl, rates_pl | 1.0 |
| langchain:ollama:bge-m3 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, fx_en, rates_pl, netconf_en, yang_pl | 1.0 |
| langchain:ollama:bge-m3 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, birds_pl, cats_en, warsaw_en, canberra_pl | 1.0 |
| langchain:ollama:bge-m3 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, birds_pl, cpi_pl | 1.0 |
| dspy:ollama:bge-m3 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, rates_pl, fx_en, yang_pl, netconf_en | 1.0 |
| dspy:ollama:bge-m3 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, rates_pl, cpi_pl, krakow_pl, canberra_pl | 1.0 |
| dspy:ollama:bge-m3 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, fx_en, cpi_pl, netconf_en, helm_en | 1.0 |
| dspy:ollama:bge-m3 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | cats_en, birds_pl, whales_en, canberra_pl, krakow_pl | 1.0 |
| dspy:ollama:bge-m3 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | whales_en, birds_pl, cats_en, canberra_pl, yang_pl | 1.0 |
| dspy:ollama:bge-m3 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | krakow_pl, warsaw_en, canberra_pl, cats_en, fx_en | 0.5 |
| dspy:ollama:bge-m3 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, helm_en, yang_pl, rates_pl, fx_en | 1.0 |
| dspy:ollama:bge-m3 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl, rates_pl | 1.0 |
| dspy:ollama:bge-m3 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, warsaw_en, krakow_pl, whales_en, cats_en | 1.0 |
| dspy:ollama:bge-m3 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | rates_pl, fx_en, warsaw_en, cpi_pl, netconf_en | 1.0 |
| dspy:ollama:bge-m3 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, whales_en, cats_en, canberra_pl, warsaw_en | 1.0 |
| dspy:ollama:bge-m3 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | krakow_pl, warsaw_en, fx_en, canberra_pl, birds_pl | 1.0 |
| dspy:ollama:bge-m3 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, netconf_en, helm_en, cpi_pl, rates_pl | 1.0 |
| dspy:ollama:bge-m3 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, fx_en, rates_pl, netconf_en, yang_pl | 1.0 |
| dspy:ollama:bge-m3 | q15 | en->en | Do whales breathe air? | whales_en | whales_en, birds_pl, cats_en, warsaw_en, canberra_pl | 1.0 |
| dspy:ollama:bge-m3 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, birds_pl, cpi_pl | 1.0 |
| lightrag:ollama:bge-m3 | q01 | pl->pl | Jak mierzy się wzrost cen w sklepach? | cpi_pl | cpi_pl, rates_pl, helm_en, canberra_pl | 1.0 |
| lightrag:ollama:bge-m3 | q02 | pl->en | Ile złotych trzeba zapłacić za dolara? | fx_en | fx_en, rates_pl, cpi_pl, canberra_pl, cats_en | 1.0 |
| lightrag:ollama:bge-m3 | q03 | pl->pl | Kto decyduje o wysokości oprocentowania kredytu? | rates_pl | rates_pl, cpi_pl, helm_en, birds_pl | 1.0 |
| lightrag:ollama:bge-m3 | q04 | pl->en | Czy kot domowy jest ssakiem? | cats_en | birds_pl, canberra_pl, cpi_pl | 0.0 |
| lightrag:ollama:bge-m3 | q05 | pl->en | Które zwierzę morskie karmi młode mlekiem? | whales_en | birds_pl, canberra_pl, helm_en | 0.0 |
| lightrag:ollama:bge-m3 | q06 | pl->en | Jakie miasto jest obecnie stolicą Polski? | warsaw_en | krakow_pl, warsaw_en, canberra_pl, cats_en, cpi_pl | 0.5 |
| lightrag:ollama:bge-m3 | q07 | pl->en | Jakim protokołem zmienia się konfigurację routera? | netconf_en | netconf_en, helm_en, yang_pl, rates_pl | 1.0 |
| lightrag:ollama:bge-m3 | q08 | pl->en | Czym są wykresy Helm w Kubernetesie? | helm_en | helm_en, yang_pl, birds_pl, cats_en | 1.0 |
| lightrag:ollama:bge-m3 | q09 | en->pl | Which city is the capital of Australia? | canberra_pl | canberra_pl, cats_en, birds_pl, cpi_pl | 1.0 |
| lightrag:ollama:bge-m3 | q10 | en->pl | Who sets the reference interest rate in Poland? | rates_pl | rates_pl, cpi_pl, birds_pl | 1.0 |
| lightrag:ollama:bge-m3 | q11 | en->pl | Is a sparrow a bird? | birds_pl | birds_pl, cats_en, canberra_pl, helm_en | 1.0 |
| lightrag:ollama:bge-m3 | q12 | en->pl | Where were Polish kings crowned? | krakow_pl | canberra_pl, birds_pl, cpi_pl | 0.0 |
| lightrag:ollama:bge-m3 | q13 | en->pl | What language describes configuration data models? | yang_pl | yang_pl, netconf_en, helm_en, rates_pl | 1.0 |
| lightrag:ollama:bge-m3 | q14 | en->pl | How is the change of consumer prices measured? | cpi_pl | cpi_pl, rates_pl, netconf_en, yang_pl, canberra_pl | 1.0 |
| lightrag:ollama:bge-m3 | q15 | en->en | Do whales breathe air? | whales_en | birds_pl, canberra_pl, helm_en | 0.0 |
| lightrag:ollama:bge-m3 | q16 | en->en | What tool packages applications for Kubernetes? | helm_en | helm_en, yang_pl, netconf_en, cpi_pl | 1.0 |
