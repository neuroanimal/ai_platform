First interactive version of the demo (Greg: static first, then several interactive versions).
In the Pages repo: `ai_platform/interactive/index.html` using Pyodide in the browser (no server).
- Check the Pyodide CDN/package sizes first (HEAD); prefer loading Pyodide from its official CDN
  (`cdn.jsdelivr.net/pyodide/...`) rather than committing it to the repo; the page must say it downloads
  about N MB on first load.
- Pure-Python/numpy/scikit-learn parts of ai_algorithms that run there: our RVM (rvm.py), the genetic
  algorithm (if DEAP is in Pyodide's package list, else a note), knowledge base forward chaining
  (knowledge_base.py), greedy/DP algorithms (algorithms/), text tokenize + n-grams + TF-IDF (text_mining).
  Load the needed .py files from the repo's raw GitHub URLs or copy them into the page folder with their
  licence header - choose one and say why.
- One small UI per demo: inputs, a Run button, the output; examples prefilled. Accessible (labels,
  keyboard, aria-live for results). Test with Playwright headless: page loads, each demo runs, output
  appears (allow a long first-load timeout). Link it from the static page.