# Document de design

À relire et valider par toute l'équipe.

## Problème
Les commentaires YouTube contiennent du spam (liens, promotion de chaînes, arnaques). Le service reçoit un commentaire et répond `spam` ou `ham`. Il **aide** la modération : il ne supprime rien seul.

## Réussir, c'est quoi ?

| Type | Métrique | Critère |
|---|---|---|
| ML | F1 sur la classe spam | ≥ 0,90 |
| Sécurité | Rappel sous la pire des attaques testées | ≥ 0,85 |
| Service | Latence p95 d'une prédiction (hors réseau) | ≤ 100 ms |
| Métier | Commentaires légitimes signalés à tort | Suivre la précision ; objectif à fixer en équipe |

## Données
UCI YouTube Spam Collection (id 380) : 1 956 commentaires, 5 vidéos. Après suppression des doublons et des labels contradictoires : 1 098 pour l'entraînement, 275 pour le test, 295 pour simuler la production (vidéo Shakira, jamais vue à l'entraînement).

L'auteur, la date et l'identifiant sont retirés dès le prétraitement.

## Baseline mesurée

| Mesure | Sans normalisation | Avec normalisation |
|---|---|---|
| F1 (test) | 0,960 | 0,956 |
| F1 (vidéo jamais vue) | 0,879 | 0,905 |
| Rappel, leetspeak | 0,372 | 0,907 |
| Rappel, homoglyphes | 0,349 | 0,922 |
| Rappel, caractères invisibles | 0,000 | 0,938 |
| Rappel, URL déguisées | 0,922 | 0,922 |

La normalisation ne change presque pas le score normal, mais rend le modèle résistant aux attaques. Le score du notebook (accuracy 0,9158) n'est pas directement comparable : données, découpage et prétraitement diffèrent.

## Limites
- Test de 275 commentaires : un écart de F1 d'environ 0,01 n'est pas significatif.
- Commentaires anciens et surtout en anglais : pas de garantie sur le français, l'arabe ou la darija. Les homoglyphes traduits pénaliseraient aussi de vrais textes russes ou grecs.
- La défense et les attaques ont été écrites ensemble : une attaque nouvelle peut passer.

## Décision
**Go** : la baseline dépasse les seuils et l'entraînement prend quelques secondes.
