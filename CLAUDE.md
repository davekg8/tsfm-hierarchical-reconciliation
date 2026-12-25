# tsfm-hierarchical-reconciliation

Étude : les modèles de fondation pour séries temporelles ont-ils encore besoin de réconciliation hiérarchique ? Données : TourismLarge (12 origines) et M5 (6 fenêtres).

## Commandes
- Installer : `pip install -e ".[dev]"` (modèles de fondation : voir README, `uni2ts` s'installe avec `--no-deps`)
- Tests : `python -m pytest -q` ; un seul fichier : `python -m pytest tests/test_m5.py -q`
- Essai de bout en bout avant tout gros run : `python scripts/run_experiment.py --config configs/m5_smoke.yaml`
- Figures de l'article : `python docs/article/make_figures.py . docs/article/figures`

## Règles de méthode
- Prévision ponctuelle = moyenne des quantiles, avec queue exponentielle (`mean_tail`) pour TimesFM 2.5, Moirai 2 et Chronos-Bolt. `mean` simple pour Chronos-2 et TimesFM 3. Les runs en médiane ne servent qu'à illustrer le piège.
- Un prétraitement s'applique à tous les modèles, ETS compris.
- Rapporter MASE et RMSSE côte à côte, et le détail par origine en plus de la moyenne.
- Les séries d'une hiérarchie ne sont pas indépendantes : conclure avec le DM par blocs et le bootstrap par sous-arbres, p-valeurs ajustées par Holm.
- Si une règle de méthode change, lister tous les runs qui en dépendent.

## Pièges
- Les configs M5 complètes prennent des heures de GPU : demander avant d'en lancer une. Une config déjà passée se relit depuis `results/*/cache`.
- `data/` et `results/` ne sont pas versionnés. Les CSV cités par l'article sont dans `docs/results/tourism_large/data/`, y compris ceux de M5.
- Deux textes à garder cohérents : `paper/main.tex` (preprint anglais) et `docs/article/article.tex` (français).
- Avant de proposer une nouvelle expérience, lire `docs/failures_and_lessons.md`. Y ajouter tout nouvel échec.
