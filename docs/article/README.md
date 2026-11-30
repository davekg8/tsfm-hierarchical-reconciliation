# Article (8 pages, français)

Article rédigé le 30/11/2026 à partir de l'état du dépôt à la PR #30.

- `article.tex` : source LaTeX ; `article.pdf` : version compilée.
- `figures/` : figures (PDF pour LaTeX, PNG pour aperçu).
- `make_figures.py` : régénère les figures depuis `docs/results/tourism_large/data` :
  `python docs/article/make_figures.py . docs/article/figures`
- Compilation : `cd docs/article && pdflatex article.tex` (deux passes).

La version anglaise du preprint est dans `paper/main.tex`.
