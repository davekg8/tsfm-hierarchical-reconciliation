# Résultats TourismLarge : Chronos-2 in-context contre réconciliation a posteriori

Analyse de trois campagnes : deux lancées sur Colab (GPU T4) le 24/11/2026, une troisième
(Chronos-2 sur 4 origines) le 25/11/2026 sur CPU, faute de GPU Colab disponible. Les
chiffres CPU et GPU sont identiques sur les origines communes.

| Campagne | Config | Modèles | Origines |
|---|---|---|---|
| In-context | [`tourism_chronos2_incontext.yaml`](../../../configs/tourism_chronos2_incontext.yaml) | naïf saisonnier, ETS, Chronos-Bolt small, Chronos-2 série par série, Chronos-2 in-context | 1 (test 2016) |
| Glissante | [`tourism_chronos_rolling.yaml`](../../../configs/tourism_chronos_rolling.yaml) | naïf saisonnier, ETS, Chronos-Bolt small | 4 (tests 2013 à 2016) |
| Chronos-2 glissante | [`tourism_chronos2_rolling.yaml`](../../../configs/tourism_chronos2_rolling.yaml) | les 5 modèles | 4 (tests 2013 à 2016) |
| Chronos-2 nettoyé | [`tourism_chronos2_clip.yaml`](../../../configs/tourism_chronos2_clip.yaml) | Chronos-2 (deux modes) avec et sans nettoyage des pics, ETS | 4 (tests 2013 à 2016) |
| Tout nettoyé | [`tourism_clip_all.yaml`](../../../configs/tourism_clip_all.yaml) | les 5 modèles, chacun avec et sans nettoyage | 4 (tests 2013 à 2016) |

TourismLarge : 555 séries, 8 niveaux (dont 304 séries Région × Motif au bas), horizon 12 mois.
Chaque modèle passe par six méthodes : aucune, BU, OLS, WLS-struct, WLS-var, MinT-shrink.
Les CSV bruts sont dans [`data/`](data/). L'origine 2016 de la campagne glissante est
identique, au chiffre près, à la campagne in-context (même cache).

> Les sections 1 et 2 portent sur l'origine 2016 seule. La **section 1 bis** reprend la
> question centrale sur les 4 origines et nuance fortement la section 1.

> **CRPS absent.** Le pipeline n'enregistre que des prévisions ponctuelles (MASE, RMSSE).
> H4 (probabiliste) n'est pas encore testable.

## En bref

- **Comparaison équitable (section 1 quater).** Avec le même nettoyage pour tous, ETS en
  profite autant que Chronos-2 (−4 % de MASE). Chronos-2 in-context nettoyé reste le
  meilleur en MASE aux 4 origines, mais avec 2 % d'avance sur ETS nettoyé au lieu de 6 %.
  En RMSSE, Chronos-2 in-context nettoyé + MinT et ETS nettoyé + MinT sont à égalité
  (0,758 contre 0,760).


0. **Mise à jour du 25/11 (section 1 ter).** Une fois les pics isolés retirés du contexte
   (0,85 % des points), **Chronos-2 in-context redevient le meilleur en MASE aux 4 origines**
   (moyenne 0,816 contre 0,846 pour Chronos-2 série par série + MinT), et **in-context + MinT
   le meilleur en RMSSE aux 4 origines** (0,758). Le point 1 ci-dessous décrit le résultat
   *sans* nettoyage.
1. **Sur 4 origines, Chronos-2 in-context ne bat plus Chronos-2 série par série + MinT en
   moyenne** (MASE global 0,846 contre 0,846, RMSSE 0,789 contre 0,769). Sur 3 années
   de test sur 4, l'in-context sans réconciliation a le meilleur MASE et l'in-context + MinT
   le meilleur RMSSE. En 2014, il s'effondre : un **pic isolé** (×10, décembre 2013, dernier
   point observé) sur deux séries « autres motifs » de l'État D est **amplifié par
   l'in-context** (MASE 25 contre 9 en série par série sur ces séries).
2. **La réconciliation ajoute encore quelque chose par-dessus l'in-context, en RMSSE
   seulement** : MinT améliore le RMSSE global aux 4 origines (−0,9 à −3,8 %), mais pas le
   MASE (+2,7 %, +0,6 %, −4,7 %, +4,5 %) et dégrade souvent le total.
3. **L'in-context ne rend pas les prévisions cohérentes** : 12 à 20 % d'écart relatif selon
   le niveau, comme Chronos-2 série par série, et **2 à 3 fois plus que ETS**.
4. **Le paradoxe « MinT améliore le RMSSE mais dégrade le MASE » vient surtout du fait que
   Chronos prévoit la médiane, pas la moyenne.** Sur des séries du bas asymétriques à
   droite, la somme des médianes sous-estime le total de 12 à 17 %. MinT corrige ce biais
   vers le haut : bon pour l'erreur quadratique, mauvais pour l'erreur absolue (dont la
   médiane est justement l'optimum). Vérifié en refaisant tourner Chronos-Bolt (section 4).

## 1 bis. Chronos-2 sur 4 origines (tests 2013 à 2016)

![Chronos-2 sur 4 origines](figures/fig5_chronos2_origines.png)

**Global (555 séries), par année de test**

| Modèle + méthode | MASE 2016 | 2015 | 2014 | 2013 | **Moy. 4** | Moy. sans 2014 | RMSSE 2016 | 2015 | 2014 | 2013 | **Moy. 4** | Moy. sans 2014 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C2 in-context | **0,839** | **0,862** | 0,975 | **0,706** | 0,846 | **0,802** | 0,768 | 0,816 | 0,862 | 0,708 | 0,789 | 0,764 |
| C2 in-context + MinT | 0,862 | 0,867 | 0,929 | 0,738 | 0,849 | 0,822 | **0,749** | **0,789** | 0,829 | **0,702** | **0,767** | **0,747** |
| C2 in-context + WLS-var | 0,847 | 0,871 | 0,933 | 0,720 | 0,843 | 0,813 | 0,763 | 0,809 | 0,841 | 0,705 | 0,780 | 0,759 |
| C2 série par série | 0,853 | 0,877 | 0,919 | 0,712 | **0,840** | 0,814 | 0,780 | 0,830 | 0,843 | 0,714 | 0,792 | 0,775 |
| C2 série par série + MinT | 0,872 | 0,875 | 0,895 | 0,742 | 0,846 | 0,830 | 0,755 | 0,799 | 0,814 | 0,707 | 0,769 | 0,753 |
| Chronos-Bolt + MinT | 0,893 | 0,883 | 0,893 | 0,779 | 0,862 | 0,852 | 0,761 | 0,802 | 0,814 | 0,735 | 0,778 | 0,766 |
| ETS + MinT | 0,893 | 0,896 | **0,883** | 0,781 | 0,863 | 0,857 | 0,763 | 0,799 | **0,794** | 0,717 | 0,768 | 0,760 |
| Naïf saisonnier | 1,165 | 1,128 | 1,105 | 0,980 | 1,095 | 1,091 | 1,037 | 1,033 | 1,031 | 0,947 | 1,012 | 1,005 |

**Lecture.**

- **Hors 2014, le classement est stable** : in-context seul a le meilleur MASE aux 3 origines,
  in-context + MinT le meilleur RMSSE aux 3 origines. L'apport du contexte (in-context contre
  série par série, sans réconciliation) va de −0,9 à −1,7 % de MASE global, et jusqu'à −7 % sur les
  États et −9 % sur les motifs.
- **2014 renverse tout.** Le dernier point observé avant cette origine (décembre 2013) est un
  pic isolé d'environ 1 450 visiteurs-nuits contre une centaine d'habitude, sur les séries
  « État D, autres motifs » et « Zone DA, autres motifs ». Chronos-2 série par série le
  prolonge déjà (prévision moyenne 490 à 530 pour un réel d'environ 100), l'in-context le
  prolonge **deux à trois fois plus** (1 200 à 1 340). Sur les 32 séries État × Motif, la seule
  série « État D, autres motifs » fait passer le MASE moyen de l'in-context de 1,02 à 1,69. L'attention de groupe
  propage donc aussi les anomalies, et c'est un risque propre à l'in-context.
- **En moyenne sur 4 origines, l'in-context ne remplace pas la réconciliation** : MASE à
  égalité avec Chronos-2 série par série + MinT (0,846), RMSSE moins bon (0,789 contre 0,769).
  Le meilleur compromis global est **in-context + WLS-var** (MASE 0,843, RMSSE 0,780), mais
  les écarts entre les quatre premières lignes restent de l'ordre de 1 à 3 %, à confirmer
  par des tests appariés.
- **Incohérence au total** : 4 à 12 % pour l'in-context selon l'origine, 6 à 16 % pour
  Chronos-2 série par série, 1,5 à 5 % pour ETS. Le constat de la section 2 tient.

## 1 ter. Nettoyer les pics du contexte (tests 2013 à 2016)

`clip_outliers` (dans `src/tsfm_hier/forecasters.py`) remplace un point par une base robuste
quand il la dépasse de plus de 5 fois le niveau moyen de sa série. La base est le maximum
entre la médiane des 12 derniers mois et la médiane du même mois sur les 3 années
précédentes. La règle touche 0,82 à 0,86 % des points selon l'origine, dont le pic de
décembre 2013 (1 458 ramené à 89 pour la série « État D, autres motifs »). Seule l'entrée du modèle change : cibles,
échelles MASE/RMSSE et résidus évalués restent les vraies valeurs.

**Global (555 séries)**

| Modèle + méthode | MASE 2016 | 2015 | 2014 | 2013 | **Moy. 4** | RMSSE 2016 | 2015 | 2014 | 2013 | **Moy. 4** |
|---|---|---|---|---|---|---|---|---|---|---|
| C2 in-context | 0,839 | 0,862 | 0,975 | 0,706 | 0,846 | 0,768 | 0,816 | 0,862 | 0,708 | 0,789 |
| C2 in-context nettoyé | 0,840 | 0,865 | **0,855** | **0,705** | **0,816** | 0,771 | 0,820 | 0,813 | 0,709 | 0,778 |
| C2 in-context nettoyé + MinT | 0,862 | 0,868 | 0,861 | 0,738 | 0,832 | **0,749** | **0,790** | **0,792** | **0,701** | **0,758** |
| C2 in-context nettoyé + WLS-var | 0,848 | 0,872 | 0,863 | 0,719 | 0,826 | 0,764 | 0,812 | 0,808 | 0,705 | 0,772 |
| C2 série par série nettoyé | 0,853 | 0,878 | 0,859 | 0,712 | 0,825 | 0,780 | 0,832 | 0,816 | 0,714 | 0,786 |
| C2 série par série nettoyé + MinT | 0,872 | 0,874 | 0,866 | 0,742 | 0,838 | 0,754 | 0,799 | 0,796 | 0,706 | 0,764 |
| C2 série par série + MinT (sans nettoyage) | 0,872 | 0,875 | 0,895 | 0,742 | 0,846 | 0,755 | 0,799 | 0,814 | 0,707 | 0,769 |
| ETS + MinT | 0,893 | 0,896 | 0,883 | 0,781 | 0,863 | 0,763 | 0,799 | 0,794 | 0,717 | 0,768 |

**Lecture.**

- **Le nettoyage ne coûte rien les années sans pic** (écarts de 0,001 à 0,004) et **répare
  2014** : MASE in-context de 0,975 à 0,855 (−12 %), État × Motif de 1,69 à 1,01.
- **Avec un contexte nettoyé, l'in-context bat la version série par série aux 4 origines**
  en MASE (−0,5 à −1,5 %) et le classement de la section 1 se rétablit : in-context seul
  meilleur MASE, in-context + MinT meilleur RMSSE, chaque fois aux 4 origines.
- **La réconciliation garde donc un rôle par-dessus l'in-context** : MinT apporte −1,1 à
  −3,7 % de RMSSE à chaque origine, au prix de +0,3 à +4,7 % de MASE (le mécanisme
  médiane / moyenne de la section 4).
- **Conséquence pratique** : l'in-context est plus sensible aux anomalies que la version
  série par série (en 2014, +6 % de MASE sans nettoyage contre −0,5 % avec). Un nettoyage
  des pics du contexte devrait faire partie du protocole pour toute comparaison
  in-context.
- Incohérence au total : le nettoyage la fait remonter en 2014 (4 % à 10 %). Le pic, présent
  dans l'État D et dans le total, « alignait » par hasard les niveaux en 2014.

## 1 quater. Le même nettoyage pour tous les modèles

`with_clipped_context` applique `clip_outliers` (k = 5) à l'entrée de n'importe quel modèle
(`seasonal_naive_clip`, `ets_clip`, `chronos_bolt_small_clip`). Pour ETS et le naïf, les
résidus ajustés sont recalculés sur la série brute : WLS-var et MinT voient les vraies
erreurs, pics compris.

**Global (555 séries), moyenne des 4 origines**

| Modèle | Sans nettoyage, aucune | Nettoyé, aucune | Nettoyé + WLS-var | Nettoyé + MinT |
|---|---|---|---|---|
| *MASE* | | | | |
| Chronos-2 in-context | 0,846 | **0,816** | 0,826 | 0,832 |
| Chronos-2 série par série | 0,840 | 0,825 | 0,833 | 0,838 |
| ETS | 0,871 | 0,834 | 0,838 | 0,841 |
| Chronos-Bolt small | 0,851 | 0,850 | 0,857 | 0,862 |
| Naïf saisonnier | 1,095 | 1,027 | 1,028 | 1,033 |
| *RMSSE* | | | | |
| Chronos-2 in-context | 0,789 | 0,778 | 0,772 | **0,758** |
| Chronos-2 série par série | 0,792 | 0,786 | 0,778 | 0,764 |
| ETS | 0,778 | 0,768 | 0,763 | 0,760 |
| Chronos-Bolt small | 0,811 | 0,810 | 0,803 | 0,778 |
| Naïf saisonnier | 1,012 | 0,944 | 0,935 | 0,935 |

**Par année de test (nettoyé)**

| | 2016 | 2015 | 2014 | 2013 |
|---|---|---|---|---|
| MASE, C2 in-context | **0,840** | **0,865** | **0,855** | **0,705** |
| MASE, ETS | 0,854 | 0,873 | 0,858 | 0,751 |
| RMSSE, C2 in-context + MinT | **0,749** | **0,790** | 0,792 | **0,701** |
| RMSSE, ETS + MinT | 0,751 | 0,794 | **0,787** | 0,709 |

**Lecture.**

- **ETS profite autant du nettoyage que Chronos-2** : −4,2 % de MASE et −1,3 % de RMSSE
  (Chronos-2 in-context : −3,5 % et −1,4 %). Le naïf saisonnier aussi (−6 %), puisqu'il
  répète le pic tel quel. **Chronos-Bolt n'y est presque pas sensible** (−0,1 %) : il
  amortissait déjà les pics.
- **En MASE, Chronos-2 in-context nettoyé reste le meilleur aux 4 origines**, mais son avance
  sur ETS nettoyé n'est plus que de 2,2 % en moyenne (0,816 contre 0,834), au lieu de 6,3 %
  contre l'ETS brut. Une partie de l'avance des TSFM venait donc de leur meilleure tenue face
  aux anomalies, pas seulement de la qualité de prévision.
- **En RMSSE, la meilleure option est une égalité** : Chronos-2 in-context nettoyé + MinT
  (0,758) et ETS nettoyé + MinT (0,760), le premier devant 3 années sur 4 avec des écarts de
  0,3 à 1,1 %. Sans tests appariés, on ne peut pas les départager.
- **La réconciliation garde le même profil** pour tous les modèles nettoyés : MinT améliore
  le RMSSE (−1 à −4 %) et dégrade un peu le MASE (+0,8 à +2 %).
- Conséquence pour le protocole : **tous les modèles doivent recevoir le même nettoyage**,
  sinon on mesure surtout la robustesse aux anomalies.

## 1. Chronos-2 in-context bat-il Chronos + MinT ? (origine 2016)

![Précision par niveau](figures/fig1_niveaux_concurrents.png)

**MASE** (plus bas = mieux ; en gras le meilleur de la ligne hors naïf saisonnier)

| Niveau | C2 in-context | C2 in-context + MinT | C2 série par série + MinT | Bolt + MinT | ETS + MinT | Naïf saisonnier |
|---|---|---|---|---|---|---|
| Total | **0,773** | 0,853 | 0,825 | 0,913 | 0,847 | 0,656 ¹ |
| État | 0,862 | **0,856** | 0,866 | 0,895 | 0,881 | 1,087 |
| Zone | **0,829** | 0,854 | 0,877 | 0,857 | 0,880 | 1,099 |
| Région | 0,836 | **0,830** | 0,835 | 0,846 | 0,834 | 1,109 |
| Motif | 0,921 | 0,916 | 0,984 | 1,001 | **0,912** | 0,863 ¹ |
| État × Motif | 0,844 | **0,821** | 0,848 | 0,862 | 0,840 | 1,125 |
| Zone × Motif | **0,843** | 0,857 | 0,876 | 0,891 | 0,895 | 1,181 |
| Région × Motif (bas) | **0,837** | 0,876 | 0,881 | 0,910 | 0,913 | 1,191 |
| **Global (555 séries)** | **0,839** | 0,862 | 0,872 | 0,893 | 0,893 | 1,165 |

**RMSSE**

| Niveau | C2 in-context | C2 in-context + MinT | C2 série par série + MinT | Bolt + MinT | ETS + MinT | Naïf saisonnier |
|---|---|---|---|---|---|---|
| Total | **0,701** | 0,800 | 0,772 | 0,802 | 0,875 | 0,753 |
| État | 0,860 | 0,845 | **0,844** | 0,846 | 0,872 | 1,132 |
| Zone | **0,783** | 0,794 | 0,803 | 0,785 | 0,818 | 1,035 |
| Région | 0,773 | **0,757** | 0,758 | 0,759 | 0,769 | 0,997 |
| Motif | 0,857 | 0,855 | 0,867 | 0,919 | **0,850** | 0,814 ¹ |
| État × Motif | 0,797 | **0,772** | 0,783 | 0,790 | 0,784 | 1,048 |
| Zone × Motif | 0,776 | **0,759** | 0,772 | 0,778 | 0,774 | 1,060 |
| Région × Motif (bas) | 0,758 | **0,734** | 0,737 | 0,747 | 0,747 | 1,040 |
| **Global (555 séries)** | 0,768 | **0,749** | 0,755 | 0,761 | 0,763 | 1,037 |

¹ Le naïf saisonnier gagne sur le total et les 4 séries Motif en 2016, une année très
proche de 2015. Il ne gagne plus nulle part ailleurs, ni en moyenne sur 4 origines.

**Lecture.**

- **Comparaison 1 du plan (in-context seul contre Chronos + MinT)** : l'in-context
  l'emporte nettement en MASE (−3,8 % global contre Chronos-2 série par série + MinT,
  −6 % contre Bolt + MinT) et en RMSSE sur le total, les États et les zones. MinT
  reprend l'avantage en RMSSE aux niveaux fins (Région, croisements avec Motif, bas). Le
  RMSSE global est donc légèrement meilleur avec MinT (0,755 contre 0,768).
- **Comparaison 2 (MinT par-dessus l'in-context)** : −2,5 % de RMSSE global, gain
  concentré sur les niveaux croisés et le bas ; mais +2,7 % de MASE global et une forte
  dégradation du total (+10 % MASE, +14 % RMSSE). La réconciliation « tire » la bonne
  prévision du total vers la somme (biaisée) des séries du bas.
- **Apport du contexte seul** (in-context contre série par série, sans réconciliation) :
  −1,6 % de MASE et −1,5 % de RMSSE au global, mais −7 % (État) à −9 % (Motif) aux niveaux
  agrégés et presque rien au bas (0,837 contre 0,843). L'attention de groupe aide surtout
  les agrégats.
- **Chronos-2 série par série contre Chronos-Bolt** : Chronos-2 est meilleur à tous les
  niveaux sauf Zone × Motif, sans réconciliation (MASE global 0,853 contre 0,860), et surtout aux agrégats.

## 2. Incohérence des prévisions de base (H1)

![Incohérence](figures/fig2_incoherence.png)

| Niveau | C2 in-context | C2 série par série | Bolt small | ETS |
|---|---|---|---|---|
| Total | 12,4 % | 16,2 % | 16,6 % | 4,7 % |
| État | 16,5 % | 16,0 % | 16,8 % | 5,2 % |
| Zone | 15,4 % | 13,0 % | 13,7 % | 6,5 % |
| Région | 16,4 % | 14,5 % | 14,9 % | 11,1 % |
| Motif | 19,8 % | 20,5 % | 21,9 % | 6,4 % |
| État × Motif | 20,2 % | 19,7 % | 19,5 % | 10,4 % |
| Zone × Motif | 15,5 % | 14,9 % | 14,1 % | 6,2 % |

Écart relatif moyen |ŷ − Σ ŷ_bas| / |ŷ| sur l'horizon (le bas est cohérent par définition).

- Les TSFM sont **2 à 3 fois plus incohérents que ETS**. Sur 4 origines, Chronos-Bolt
  reste entre 8 et 17 % au total contre 1,5 à 5 % pour ETS.
- L'in-context ne réduit l'incohérence qu'au total (12 % contre 16 %). Ailleurs il est
  au même niveau, voire un peu au-dessus, que Chronos-2 série par série. Voir les 555
  séries ensemble ne suffit pas au modèle pour en déduire la contrainte d'agrégation.
- Cause probable de l'écart avec ETS : section 4 (médiane contre moyenne).

## 3. Stabilité sur 4 origines (Chronos-Bolt, ETS)

![Effet de MinT par origine](figures/fig3_gain_mint_origines.png)

**Global, moyenne des 4 origines**

| Modèle | Méthode | MASE | RMSSE | Effet MinT MASE | Effet MinT RMSSE |
|---|---|---|---|---|---|
| Chronos-Bolt small | aucune | **0,851** | 0,811 | | |
| Chronos-Bolt small | MinT | 0,862 | 0,778 | +1,3 % (2 origines sur 4 pires) | −4,1 % (4 sur 4 meilleures) |
| Chronos-Bolt small | WLS-var | 0,858 | 0,803 | | |
| ETS | aucune | 0,871 | 0,778 | | |
| ETS | MinT | 0,863 | **0,768** | −0,9 % (4 sur 4) | −1,3 % (4 sur 4) |
| Naïf saisonnier | — | 1,095 | 1,012 | | |

- **En RMSSE, le gain de MinT est robuste** pour Chronos-Bolt : de −2,7 % à −5,9 % selon
  l'origine, et plus grand que pour ETS (−1,0 à −1,6 %).
- **En MASE, il ne l'est pas** : +3,8 %, −1,7 %, +0,2 %, +3,0 %. La dégradation vient
  toujours du niveau le plus bas (+1,6 à +7,5 %), qui pèse 304 séries sur 555 dans la
  moyenne globale. Aux niveaux intermédiaires (Zone, Région, État × Motif), MinT
  améliore le MASE à presque toutes les origines.
- **Le total et les 4 séries Motif sont instables** pour les deux modèles (de −13 % à
  +14 % selon l'année). Ce sont 5 séries seulement : il faudra des tests appariés avant de
  conclure quoi que ce soit à ces niveaux.
- ETS + MinT reste le meilleur RMSSE moyen (0,768) de la campagne glissante ; Chronos-Bolt
  est meilleur en MASE. Rappel : Tourism est dans le corpus d'entraînement de Chronos, le
  niveau absolu des TSFM est donc flatté.

## 4. Pourquoi MinT améliore le RMSSE mais dégrade le MASE

Le pipeline prend comme prévision ponctuelle la **médiane** de Chronos (q0,5, voir
`_chronos_mean` dans `src/tsfm_hier/forecasters.py`). Or :

- La médiane minimise l'erreur absolue (MASE), la moyenne minimise l'erreur quadratique
  (RMSSE). MinT est une projection optimale **au sens quadratique**.
- Les séries du bas de Tourism sont petites et asymétriques à droite : pour 99 % d'entre
  elles, la médiane de Chronos-Bolt est sous la moyenne de ses quantiles.
- La somme de médianes n'est pas la médiane de la somme. **La somme des médianes du bas
  sous-estime le total réel de 12 à 17 %** selon l'origine, alors que la prévision directe
  du total est juste à quelques pour cent près ([`data/bias_check.csv`](data/bias_check.csv)).
  C'est l'essentiel de l'incohérence mesurée en section 2, et cela explique le MASE de
  2,3 à 2,7 du Bottom-Up au total.
- MinT résout ce conflit en remontant les prévisions du bas vers la moyenne : le RMSSE du
  bas baisse, le MASE du bas monte.

**Vérification.** [`scripts/check_median_bias.py`](../../../scripts/check_median_bias.py)
refait tourner Chronos-Bolt small (CPU, environ 2 minutes) sur les 4 origines, avec la
médiane puis la moyenne des quantiles 0,1 à 0,9, et réconcilie les deux. Les chiffres
« médiane » reproduisent exactement ceux de Colab.

![Médiane contre moyenne](figures/fig4_mediane_vs_moyenne.png)

| Prévision ponctuelle | Méthode | MASE global | RMSSE global | Somme du bas / total réel |
|---|---|---|---|---|
| médiane (actuel) | aucune | 0,851 | 0,811 | 0,83 à 0,88 |
| médiane (actuel) | MinT | 0,862 | 0,778 | cohérent |
| moyenne des quantiles | aucune | **0,850** | 0,789 | 0,89 à 0,94 |
| moyenne des quantiles | MinT | 0,858 | **0,775** | cohérent |

- Passer à la moyenne améliore le RMSSE de base de 2,7 % sans toucher au MASE, et réduit
  d'environ un tiers le biais du bas.
- Le gain de MinT en RMSSE tombe alors de −4,1 % à −1,8 % : **près de la moitié du gain
  apparent de MinT sur Chronos n'est qu'une correction du biais de la médiane**. Le reste
  (−1,8 %) est du même ordre que pour ETS (−1,3 %).
- MinT dégrade encore un peu le MASE (+0,9 %) : l'effet ne disparaît pas complètement,
  la moyenne des 9 quantiles restant elle-même sous la vraie moyenne (queue droite coupée
  à q0,9).

## 5. Confrontation aux hypothèses

| Hypothèse | Verdict provisoire | Éléments |
|---|---|---|
| **H1** — les TSFM sont incohérents, d'une ampleur comparable à ETS | **Incohérents : oui. Comparables : non, 2 à 3 fois plus.** | Section 2. Cause identifiée : prévision médiane sur séries asymétriques. L'in-context ne corrige pas. |
| **H2** — MinT améliore toujours les TSFM, mais moins qu'ETS | **Rejetée telle quelle.** En RMSSE, le gain est *plus grand* pour Chronos (−4,1 % contre −1,3 %) ; en MASE il est *négatif* (+1,3 %). | Une fois la médiane remplacée par la moyenne, le gain RMSSE de MinT sur Chronos (−1,8 %) se rapproche de celui d'ETS. Sur Chronos-2 in-context (4 origines) : RMSSE meilleur aux 4 origines (−0,9 à −3,8 %), MASE meilleur 1 fois sur 4. |
| **H3** — le gain se concentre aux niveaux bas | **Plutôt rejetée.** | Le gain le plus net est aux niveaux intermédiaires et croisés (État, Zone, Région, État × Motif). Au bas, MinT améliore le RMSSE mais dégrade le MASE. Au total, l'effet est instable, souvent négatif. |
| **H4** — la réconciliation probabiliste améliore le CRPS | **Non testée.** | Le pipeline n'enregistre pas encore de quantiles ni de CRPS. |

**Question centrale (mise à jour après nettoyage, section 1 ter).** Avec un contexte nettoyé
des pics isolés, Chronos-2 in-context est le meilleur modèle en MASE aux 4 origines et
in-context + MinT le meilleur en RMSSE aux 4 origines : l'in-context ne rend pas la
réconciliation inutile, il en devient la meilleure base. Sans nettoyage (ci-dessous), la
conclusion était plus pessimiste.

*Sans nettoyage :* sur 4 origines, Chronos-2 in-context **ne remplace pas** la
réconciliation. Il est le meilleur en MASE 3 années sur 4, mais une seule anomalie dans
l'historique suffit à le faire passer derrière Chronos-2 série par série + MinT, et il reste
moins bon en RMSSE. Ses prévisions sont nettement incohérentes. La meilleure option
mesurée est **in-context + réconciliation** (MinT pour le RMSSE, WLS-var pour un compromis
MASE / RMSSE) : la réconciliation reste utile une fois l'in-context utilisé.

## 6. Prochaines étapes proposées

1. ~~Chronos-2 sur les 4 origines~~ : fait (section 1 bis).
2. ~~Robustesse aux anomalies~~ : fait (sections 1 ter et 1 quater). Reste à tester la
   sensibilité au seuil k (3, 5, 8).
3. **Enregistrer les quantiles** des TSFM (et pas seulement q0,5) : permet le CRPS (H4),
   la moyenne comme prévision ponctuelle, et la réconciliation probabiliste.
4. **Ajouter une option `point: median | mean`** aux forecasters Chronos et refaire les
   deux campagnes avec la moyenne : c'est la comparaison équitable avec ETS pour H1 et H2.
5. **Tests appariés** (Wilcoxon série par série, puis Friedman / Nemenyi, MCB) au lieu de
   moyennes par niveau ; garder les métriques par série dans les sorties.
6. Ensuite seulement : groupes d'environ 100 séries pour Chronos-2, TimesFM, Moirai,
   Top-Down, puis M5.
