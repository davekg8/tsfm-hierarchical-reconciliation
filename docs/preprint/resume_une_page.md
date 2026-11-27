# Résumé d'une page (pour le mail à Mme Malek)

**Titre provisoire.** Les modèles de fondation pour séries temporelles ont-ils encore besoin de
la réconciliation ? Une évaluation zero-shot sur des données hiérarchiques
(*Do Time Series Foundation Models Still Need Forecast Reconciliation? A Zero-Shot Evaluation
on Hierarchical Data*).

**Origine.** Pendant mon stage en Allemagne, je travaillais sur la prévision hiérarchique avec
Chronos. Je voulais tester Chronos combiné à MinT sans en avoir eu le temps ; ce projet reprend
cette question de façon systématique.

**Question.** Les modèles de fondation (TSFM) utilisés en zero-shot donnent-ils des prévisions
cohérentes sur une hiérarchie, et la réconciliation classique (Bottom-Up, Top-Down, OLS, WLS,
MinT) leur apporte-t-elle encore un gain ? Un modèle « in-context », qui voit toute la
hiérarchie en une entrée (Chronos-2, TimesFM 3), rend-il la réconciliation inutile ?

**Protocole.** 7 TSFM (Chronos-Bolt, Chronos-2, TimesFM 2.5 et 3, Moirai 2, dont deux en mode
in-context) face à ETS, sur deux hiérarchies opposées : TourismLarge (555 séries mensuelles,
12 années de test) et un sous-échantillon de M5 (2 114 séries journalières intermittentes,
6 fenêtres de test). 6 méthodes de réconciliation et 3 variantes de Top-Down ; résidus des TSFM
reconstruits par backtest à un pas ; MinT à rang faible pour M5 ; tests appariés (Wilcoxon,
Diebold-Mariano par blocs, MCB) avec correction de Holm. Le gain de la réconciliation est
mesuré pour chaque modèle comparé à lui-même, ETS servant de référence.

**Résultats principaux (provisoires).**

1. Les TSFM sont plus précis qu'ETS : −3,5 à −5,4 % de MASE sur Tourism (établi dans le temps
   pour les deux modèles in-context), −4 à −8 % de WRMSSE sur M5 (entre séries seulement).
2. Ils ne sont pas cohérents, même en in-context, et le niveau d'incohérence dépend d'abord de
   la prévision ponctuelle retenue : avec la médiane (sortie par défaut), 32 à 41 %
   d'incohérence sur M5 contre 3 % pour ETS ; avec la moyenne, 6 % contre 4 %.
3. La réconciliation garde un petit gain sur Tourism (MinT : −1 à −2 % de RMSSE, autant que
   pour ETS) et n'apporte presque rien sur M5, où WLS-struct est la seule méthode qui aide
   tous les modèles. MinT à rang faible déraille parfois quand les résidus sont trop peu
   nombreux.
4. L'in-context n'est pas une alternative à la réconciliation : son gain de précision sur le mode
   série par série est faible (0 à 2 %) et la taille des groupes ne change presque rien. Nous reproduisons le chiffre
   d'incohérence univarié du papier Chronos-2 (15,2 %), pas celui de l'in-context (4,4 %).
5. Contribution méthodologique : la médiane, et la moyenne tirée d'une grille de quantiles
   tronquée à 0,1-0,9, faussent Bottom-Up, l'incohérence et le gain de MinT. Nous proposons un
   contrôle simple (somme du bas rapportée au Total) et une correction de queue.

**Limites assumées.** Deux jeux de données seulement ; pas d'évaluation probabiliste (CRPS) ni
d'ERM ; contamination possible du pré-entraînement (l'avance des TSFM s'efface sur 2014-2016) ;
MinT limité par 28 résidus pour 2 114 séries sur M5 ; tests entre séries qui ignorent la
dépendance hiérarchique (correction en cours).

**Ce qu'il reste à faire.** Refaire les campagnes Tourism en moyenne (comme M5), ajouter des
tests par sous-arbre, puis rédiger. Dépôt visé : arXiv, puis une revue ou un atelier à choisir.

**Ce que je vous demande.** Votre avis sur la question et sur la portée des résultats, sur les
limites qu'il faudrait lever avant de diffuser (en particulier le probabiliste et un troisième
jeu de données), et sur le lieu de publication le plus adapté.
