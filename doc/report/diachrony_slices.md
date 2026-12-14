# Diachrony over three centuries: bootstrap over documents and genre baseline


**Decision:** supports_diachronic = False. Rule: for both transitions the top-list overlap must exceed the best genre baseline and at least 5 stable words must lie beyond the baseline, in both bootstrap units. Per unit: {'paragraph': False, 'book': False}.
Wolne Lektury, Polish originals, epoch as proxy of the date. 20 replicates per unit, top 30, a word is stable when it is in the top list in at least 80 % of the replicates. Spelling normalised (`normalise_spelling`), no lemmas.

## Slices (equal text budget)

| slice | kind | books | paragraphs | tokens | MB |
|---|---|---|---|---|---|
| 17th (Barok) | Epika | 5 | 1527 | 275631 | 2.29 |
| 18th (Oświecenie) | Epika | 210 | 2974 | 269183 | 2.30 |
| 19th (Romantyzm, Pozytywizm) | Epika | 22 | 9272 | 306728 | 2.55 |
| 19th Epika | Epika | 89 | 6131 | 300997 | 2.31 |
| 19th Liryka | Liryka | 323 | 4322 | 241552 | 2.30 |
| 19th Dramat | Dramat | 21 | 12976 | 249519 | 2.34 |

## Bootstrap over paragraphs: summary

| comparison | role | top overlap | rank rho | stable words | stable beyond baseline |
|---|---|---|---|---|---|
| 17th (Barok) -> 18th (Oświecenie) | transition | 0.11 | 0.56 | 0 | 0 |
| 18th (Oświecenie) -> 19th (Romantyzm, Pozytywizm) | transition | 0.11 | 0.53 | 1 | 1 |
| 19th Epika -> 19th Liryka | baseline | 0.09 | 0.42 | 0 | 0 |
| 19th Epika -> 19th Dramat | baseline | 0.08 | 0.41 | 0 | 0 |

### 17th (Barok) -> 18th (Oświecenie) (paragraph): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| jemu | 29.3 | 37.6 | 0.610 | 0.75 |  |
| taka | 49.8 | 54.0 | 0.574 | 0.60 |  |
| rady | 31.0 | 32.3 | 0.614 | 0.55 |  |
| panu | 57.4 | 61.2 | 0.568 | 0.50 |  |
| przedtem | 63.1 | 60.2 | 0.562 | 0.50 |  |
| zatem | 85.9 | 87.3 | 0.544 | 0.45 |  |
| skąd | 63.6 | 60.9 | 0.556 | 0.40 |  |
| takiego | 66.2 | 50.2 | 0.546 | 0.40 |  |
| przeto | 98.2 | 93.9 | 0.525 | 0.40 |  |
| wielkim | 45.0 | 43.4 | 0.579 | 0.35 |  |
| samo | 54.3 | 47.2 | 0.564 | 0.35 |  |
| póki | 72.6 | 67.8 | 0.547 | 0.35 |  |
| wielkiej | 91.2 | 90.2 | 0.529 | 0.35 |  |
| ręku | 97.2 | 95.6 | 0.525 | 0.35 |  |
| jednej | 72.8 | 59.7 | 0.544 | 0.30 |  |

### 18th (Oświecenie) -> 19th (Romantyzm, Pozytywizm) (paragraph): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| póki | 14.0 | 23.4 | 0.654 | 0.85 | yes |
| chyba | 38.0 | 36.6 | 0.579 | 0.60 |  |
| swojego | 45.2 | 50.6 | 0.561 | 0.55 |  |
| zamiast | 47.6 | 52.7 | 0.581 | 0.55 |  |
| innego | 52.8 | 54.7 | 0.561 | 0.50 |  |
| widzieć | 66.8 | 72.1 | 0.543 | 0.50 |  |
| jedno | 51.7 | 59.7 | 0.562 | 0.45 |  |
| mogło | 47.4 | 44.5 | 0.560 | 0.40 |  |
| takiego | 45.5 | 35.3 | 0.557 | 0.35 |  |
| dom | 72.5 | 79.7 | 0.528 | 0.35 |  |
| postać | 73.3 | 69.3 | 0.545 | 0.35 |  |
| wolno | 74.2 | 70.5 | 0.532 | 0.35 |  |
| przyszło | 77.8 | 81.1 | 0.524 | 0.35 |  |
| bądź | 82.0 | 81.1 | 0.527 | 0.35 |  |
| pokoju | 60.8 | 52.1 | 0.535 | 0.30 |  |

### 19th Epika -> 19th Liryka (paragraph): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| jéj | 19.9 | 26.1 | 0.624 | 0.60 |  |
| próżno | 58.4 | 72.9 | 0.546 | 0.50 |  |
| wkrótce | 66.5 | 71.6 | 0.533 | 0.45 |  |
| wreszcie | 80.2 | 104.3 | 0.520 | 0.45 |  |
| drogę | 81.8 | 75.0 | 0.512 | 0.45 |  |
| nowe | 97.1 | 109.3 | 0.503 | 0.45 |  |
| cała | 104.1 | 110.9 | 0.499 | 0.45 |  |
| pół | 63.2 | 53.6 | 0.528 | 0.40 |  |
| swoim | 64.2 | 63.5 | 0.524 | 0.40 |  |
| zaraz | 73.5 | 77.2 | 0.522 | 0.40 |  |
| skoro | 112.5 | 126.4 | 0.503 | 0.40 |  |
| oko | 60.9 | 53.2 | 0.527 | 0.35 |  |
| widzieć | 70.5 | 70.0 | 0.515 | 0.35 |  |
| dosyć | 100.6 | 100.8 | 0.514 | 0.35 |  |
| jedną | 64.5 | 53.9 | 0.520 | 0.30 |  |

### 19th Epika -> 19th Dramat (paragraph): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| mówi | 48.6 | 65.8 | 0.554 | 0.65 |  |
| pokoju | 66.0 | 76.5 | 0.537 | 0.50 |  |
| dzieje | 81.8 | 100.0 | 0.524 | 0.50 |  |
| drogę | 66.0 | 74.5 | 0.534 | 0.40 |  |
| idzie | 58.5 | 54.1 | 0.525 | 0.35 |  |
| tutaj | 70.2 | 69.1 | 0.526 | 0.35 |  |
| strach | 104.8 | 95.6 | 0.506 | 0.35 |  |
| chodzi | 115.0 | 100.8 | 0.494 | 0.35 |  |
| dawno | 119.0 | 105.6 | 0.484 | 0.35 |  |
| czasu | 130.7 | 109.6 | 0.484 | 0.35 |  |
| stąd | 69.8 | 79.0 | 0.523 | 0.30 |  |
| pół | 79.0 | 65.9 | 0.512 | 0.30 |  |
| drogi | 103.5 | 82.4 | 0.490 | 0.30 |  |
| chwila | 105.5 | 93.6 | 0.497 | 0.30 |  |
| chwilę | 114.2 | 115.2 | 0.492 | 0.30 |  |

## Bootstrap over books: summary

| comparison | role | top overlap | rank rho | stable words | stable beyond baseline |
|---|---|---|---|---|---|
| 17th (Barok) -> 18th (Oświecenie) | transition | 0.05 | 0.34 | 0 | 0 |
| 18th (Oświecenie) -> 19th (Romantyzm, Pozytywizm) | transition | 0.06 | 0.30 | 0 | 0 |
| 19th Epika -> 19th Liryka | baseline | 0.05 | 0.24 | 0 | 0 |
| 19th Epika -> 19th Dramat | baseline | 0.07 | 0.31 | 0 | 0 |

### 17th (Barok) -> 18th (Oświecenie) (book): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| wielkiej | 85.5 | 101.1 | 0.508 | 0.45 |  |
| dopiero | 78.9 | 98.5 | 0.497 | 0.30 |  |
| samego | 101.2 | 83.5 | 0.469 | 0.30 |  |
| wielkim | 119.7 | 95.7 | 0.452 | 0.30 |  |
| jednego | 127.3 | 129.4 | 0.457 | 0.30 |  |
| ziemi | 93.0 | 68.7 | 0.465 | 0.25 |  |
| wszystkim | 102.2 | 89.8 | 0.460 | 0.25 |  |
| wielką | 102.8 | 91.0 | 0.458 | 0.25 |  |
| rzecz | 89.9 | 91.5 | 0.467 | 0.20 |  |
| chcąc | 91.0 | 73.8 | 0.467 | 0.20 |  |
| wziął | 94.7 | 92.0 | 0.477 | 0.20 |  |
| prawie | 96.7 | 77.0 | 0.464 | 0.20 |  |
| ziemię | 97.8 | 84.4 | 0.487 | 0.20 |  |
| mało | 116.4 | 90.4 | 0.445 | 0.20 |  |
| dalej | 128.2 | 103.8 | 0.451 | 0.20 |  |

### 18th (Oświecenie) -> 19th (Romantyzm, Pozytywizm) (book): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| zbyt | 55.2 | 63.5 | 0.552 | 0.45 |  |
| potrzeba | 106.4 | 107.1 | 0.494 | 0.35 |  |
| całym | 110.9 | 136.0 | 0.500 | 0.35 |  |
| wielką | 80.2 | 66.6 | 0.497 | 0.30 |  |
| chcąc | 117.1 | 164.5 | 0.490 | 0.30 |  |
| świat | 122.5 | 102.6 | 0.477 | 0.30 |  |
| ręku | 137.6 | 162.8 | 0.488 | 0.30 |  |
| wcale | 71.3 | 62.1 | 0.514 | 0.25 |  |
| stało | 87.4 | 74.8 | 0.512 | 0.25 |  |
| lud | 102.3 | 149.8 | 0.512 | 0.25 |  |
| dom | 109.2 | 141.6 | 0.508 | 0.25 |  |
| gdyż | 135.9 | 165.4 | 0.489 | 0.25 |  |
| takiego | 63.8 | 41.5 | 0.523 | 0.20 |  |
| jakie | 109.0 | 87.5 | 0.486 | 0.20 |  |
| śmierci | 116.9 | 88.1 | 0.472 | 0.20 |  |

### 19th Epika -> 19th Liryka (book): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| nieba | 102.3 | 112.7 | 0.467 | 0.40 |  |
| głowie | 86.6 | 85.5 | 0.478 | 0.35 |  |
| czasu | 100.9 | 82.4 | 0.465 | 0.35 |  |
| którą | 125.8 | 125.7 | 0.463 | 0.35 |  |
| wkrótce | 145.7 | 187.7 | 0.472 | 0.35 |  |
| drogę | 99.9 | 108.3 | 0.481 | 0.30 |  |
| nowe | 104.3 | 91.4 | 0.469 | 0.25 |  |
| człowieka | 106.0 | 105.0 | 0.453 | 0.25 |  |
| słowa | 114.7 | 107.0 | 0.446 | 0.25 |  |
| musi | 117.0 | 96.4 | 0.473 | 0.25 |  |
| tutaj | 123.5 | 113.2 | 0.450 | 0.25 |  |
| człowiek | 127.0 | 108.9 | 0.447 | 0.25 |  |
| cała | 142.1 | 114.8 | 0.429 | 0.25 |  |
| byłem | 167.7 | 117.5 | 0.443 | 0.25 |  |
| długo | 179.3 | 184.2 | 0.425 | 0.25 |  |

### 19th Epika -> 19th Dramat (book): the 15 words most often in the top list; 'stable' = in it in at least 80 % of the replicates (none is listed as stable when the column is empty)

| word | mean rank | rank sd | mean distance | share in top 30 | stable |
|---|---|---|---|---|---|
| mówi | 55.4 | 94.6 | 0.542 | 0.70 |  |
| idzie | 81.6 | 76.3 | 0.503 | 0.45 |  |
| koło | 149.2 | 140.6 | 0.461 | 0.35 |  |
| dosyć | 76.4 | 62.9 | 0.497 | 0.30 |  |
| stąd | 110.8 | 99.7 | 0.481 | 0.30 |  |
| kiedyś | 120.8 | 118.8 | 0.478 | 0.30 |  |
| czasem | 123.4 | 116.0 | 0.467 | 0.30 |  |
| żem | 156.3 | 131.7 | 0.463 | 0.30 |  |
| widzisz | 53.6 | 44.6 | 0.514 | 0.25 |  |
| śmierć | 78.3 | 52.0 | 0.492 | 0.25 |  |
| drogę | 87.3 | 102.5 | 0.493 | 0.25 |  |
| wkrótce | 92.5 | 82.9 | 0.496 | 0.25 |  |
| chodzi | 105.3 | 86.5 | 0.481 | 0.25 |  |
| chwilę | 111.1 | 88.7 | 0.473 | 0.25 |  |
| dzisiaj | 114.2 | 130.1 | 0.479 | 0.25 |  |
