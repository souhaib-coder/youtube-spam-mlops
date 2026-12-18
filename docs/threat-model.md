# Modèle de menaces

Références : OWASP Machine Learning Security Top 10, MITRE ATLAS.

**Actifs** : données d'entraînement, modèle, registre, secrets, disponibilité de l'API.
**Attaquants** : spammeur externe, contributeur malveillant ou compte compromis, dépendance piégée.

| Menace | Contrôle | État | Preuve |
|---|---|---|---|
| Empoisonnement des labels | `src/validate.py` : accord en validation croisée ≥ 0,85 | Fait | 0,92 sur les données saines, 0,73 avec 20 % de labels inversés : pipeline bloqué |
| Données modifiées sans trace | Empreintes DVC, revue de PR | Fait (revue à activer sur GitHub) | `dvc status` |
| Évasion (texte déguisé) | `normalize()` et seuil de robustesse dans le gate | Fait | `docs/design.md` |
| Modèle faible promu | `src/gate.py`, promotion manuelle en `champion` | Fait | Modèle sans normalisation refusé |
| Secret publié | Gitleaks en CI | Écrit, à voir tourner sur GitHub | Job `security` |
| Registre lisible avec la clé publique Supabase | Data API désactivée, buckets privés | Fait | Lecture réussie (HTTP 200) sur un Supabase local avec la Data API active ; désactivée sur le projet en ligne |
| Dépendance vulnérable | pip-audit, versions directes figées | Fait | Aucune faille connue au 16/12/2026 |
| Code dangereux | Bandit | Fait | Aucune alerte moyenne ou haute |
| Fuite de données personnelles | Auteur, date, identifiant supprimés | Fait | Test automatique |
| Modèle remplacé (`joblib` exécute du code) | SHA-256 enregistré ; vérification au chargement | **Lot 3** | |
| Abus de l'API | Clé, taille maximale, limite de débit | **Lot 3** | |
| Image vulnérable | Trivy, SBOM, utilisateur non-root | **Lot 4** | |
| Mouvement latéral | RBAC, NetworkPolicy | **Lot 5** | |

## Risques acceptés
- `model.joblib` référence `src/features.py` par son chemin, sans en contenir le code. L'API doit embarquer le `src/` du commit indiqué par le tag `git_commit` du modèle ; sinon un rollback donnerait un autre prétraitement.
- 5 % de labels inversés passent le contrôle (accord de 0,87) ; à partir de 10 %, c'est bloqué. Un empoisonnement ciblé et discret resterait invisible.
- Les dépendances indirectes ne sont pas figées.
- Les données brutes contiennent des pseudonymes publics : le remote DVC doit rester privé.
- La clé S3 de Supabase est partagée par l'équipe et donne accès à tous les buckets. Seuls ceux qui utilisent MLflow reçoivent le mot de passe de la base.
