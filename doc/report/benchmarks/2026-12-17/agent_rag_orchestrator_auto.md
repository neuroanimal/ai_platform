# Agent RAG orchestrator auto 2026-12-17

> 11 tasks about a fictional firm (facts only in the corpus), per model and variant: a small, targeted comparison, not a general agent benchmark. 'Right' is the rule-based screening (candidate_correct); 'Facts found' means the documents holding the facts were retrieved (rag) or returned by the agent's searches.

## Summary

| Model | Variant | Right (of 11) | Lookup | Lookup + calc | General | Facts found | Model calls | Seconds | Not answered |
|---|---|---|---|---|---|---|---|---|---|
| auto | orchestrator | 10 | 4/4 | 4/5 | 2/2 | 9/9 | 2.55 | 49.1 | 0 |

## Every run

| Model | Variant | Task | Kind | Question | Expected | Answer | Screening | Tools used | Facts found | Seconds | Stop |
|---|---|---|---|---|---|---|---|---|---|---|---|
| auto | orchestrator | lookup_trucks_pl | lookup | Ile ciężarówek elektrycznych ma firma Nordwind? | 19 | Firma Nordwind posiada 19 ciężarówek elektrycznych. Są one ładowane nocą w Gdyni. [1] | candidate_correct_result_only | search_documents | yes | 55.71 | answered |
| auto | orchestrator | lookup_code_en | lookup | What is the access code of Nordwind warehouse number 7? | 4512 | The access code to Nordwind warehouse number 7 is 4512, and it changes every quarter. [1] | candidate_correct_result_only | search_documents | yes | 26.4 | answered |
| auto | orchestrator | lookup_support_pl | lookup | Do której godziny działa obsługa klienta Nordwind w dni robocze? | 16:45\|16.45 | Obsługa klienta Nordwind działa w dni robocze od 7:15 do 16:45. Informację tę potwierdza dokument [1], który precyzuje godziny pracy centrum wsparcia. | candidate_correct | search_documents | yes | 45.92 | answered |
| auto | orchestrator | lookup_founder_en | lookup | Who founded Nordwind Logistyka? | Halina Wrzos\|Haliny Wrzos\|Halinę Wrzos\|Halinie Wrzos\|Haliną Wrzos | Nordwind Logistyka została założona przez Halinę Wrzos w 2011 roku. Jest to fikcyjna firma przewozowa z siedzibą w Gdyni. [1] | candidate_correct | search_documents | yes | 29.18 | answered |
| auto | orchestrator | calc_year_en | lookup_calc | How much does one year of the Nordwind Express subscription cost in total, in zloty? | 588 | The cost of one year of the Nordwind Express subscription is 49 zł miesięcznie. To find the total cost for a year, we multiply the monthly cost by 12. 49 zł/miesiąc * 12 miesięcy = 588 zł. Therefore, | candidate_correct_result_only | search_documents | yes | 38.25 | answered |
| auto | orchestrator | calc_year_pl | lookup_calc | Ile przesyłek maksymalnie obejmuje abonament Nordwind Express przez 12 miesięcy? | 360 | Abonament Nordwind Express kosztuje 49 zł miesięcznie i obejmuje do 30 przesyłek miesięcznie. Zakładając, że limit przesyłek jest stały w każdym miesiącu, przez 12 miesięcy można wysłać maksymalnie 30 | candidate_correct_result_only | search_documents | yes | 38.21 | answered |
| auto | orchestrator | calc_diesel_pl | lookup_calc | Ile ciężarówek firmy Nordwind nie jest elektrycznych? | 22 | Firma Nordwind posiada łącznie 41 ciężarówek, z czego 19 jest elektrycznych. Aby obliczyć liczbę ciężarówek nieelektrycznych, należy odjąć liczbę ciężarówek elektrycznych od całkowitej liczby ciężarów | candidate_correct_result_only | search_documents, search_documents, calculator | yes | 83.5 | answered |
| auto | orchestrator | calc_minutes_en | lookup_calc | For how many minutes per working day is Nordwind customer support available? | 570 | Nordwind customer support is available for 1440 minutes per working day. This was calculated by converting the start and end times (7:15 and 16:45) into decimal hours and then multiplying by 60. [1] | manual_review | search_documents, calculator | yes | 79.78 | answered |
| auto | orchestrator | calc_years_pl | lookup_calc | Ile lat minęło od założenia firmy Nordwind do zakończenia projektu Orion? | 14 | Od założenia firmy Nordwind w 2011 roku do zakończenia projektu Orion 14 marca 2025 roku minęło 14 lat. Projekt został ukończony z dwumiesięcznym opóźnieniem w stosunku do planowanego terminu. [1], [2 | candidate_correct_result_only | search_documents, search_documents, calculator | yes | 84.86 | answered |
| auto | orchestrator | general_capital_pl | general | Jakie miasto jest stolicą Polski? | Warszawa\|Warszawie\|Warszawę\|Warszawy\|Warsaw | Stolicą Polski jest Warszawa. Jest to największe miasto w kraju pod względem liczby ludności i powierzchni. Warszawa jest również ważnym ośrodkiem politycznym, gospodarczym i kulturalnym, gdzie znajdu | candidate_correct |  |  | 32.49 | answered |
| auto | orchestrator | general_mult_en | general | What is 12 times 12? | 144 | 12 razy 12 wynosi **144**. | candidate_correct_result_only |  |  | 26.23 | answered |
