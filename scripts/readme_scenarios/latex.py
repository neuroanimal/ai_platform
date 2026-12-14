from ai_platform.common.latex.pgfplots_adapter import PGFPlotsAdapter

tex = PGFPlotsAdapter(); tex.initialize({})
source = tex.render("\\addplot {x^2};")        # a complete LaTeX document
print(source.splitlines()[0], "...", len(source), "chars")
# tex.compile(source, "plot.pdf") runs latexmk: needs TeX Live with the 'standalone' class
