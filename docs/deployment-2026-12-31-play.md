# Livraison Play du 31 décembre 2026

Révision applicative : `dfe7e73c89cc15c0a687b557e60df2f80411617f`.
Tag : `play-cover-manual-start-preserve-lessons-2026-12-31`.
Livrée sur staging puis production, sans import de données locales ou staging.

## Périmètre et images

Le front Learning provient de l’archive du tag poussé. Le backend conserve
l’image active du 27 décembre (`48d634f12b8a2bbad32bb8b90c1a922b42274101`),
avec seulement les fichiers Learning `models.py`, `routes.py`, `schemas.py` et
la migration `20261230_07` issus du tag. Cette construction conserve les dépendances
et les autres modules du backend actif ; elle ne livre pas les autres changements
backend de la branche de développement. Aucun autre front n’a été reconstruit.

| Service | Image identique sur les deux slots |
| --- | --- |
| backend | `sha256:35fcfd54eeb105ddaf21733d4d7ddd5209670a1c70225272bb4fdce79ff0c98b` |
| learning | `sha256:9038032ec934a6e16a1b8bec48252125dc29b81d0e916636876d7b1bb2953b3a` |

Le bundle public `main-66WVCCVP.js` correspond à l’image livrée : SHA-256
`6b570c5e2688c0e9ca60fdc39b43f284879c8c5848a894c20e5854ebda77adab`.
Les marqueurs spécifiques `DEPLOYED_BACKEND_*` et `DEPLOYED_LEARNING_*` sont
actualisés dans chaque slot ; les marqueurs globaux et des autres fronts restent
inchangés. Pour le backend, le périmètre est celui de la surcouche décrit ci-dessus.

## Données conservées et vérifications

Les configurations actives de chaque slot et `production-preserve-users.yml`
ont été réutilisées, avec une surcharge des images backend/Learning uniquement.
Les variables d’environnement ont été comparées sans les afficher. Les montages
backend et les volumes PostgreSQL/MinIO sont conservés. Caddy est inchangé ;
les 44 autres conteneurs ont gardé leur identifiant.

Migration additive `20261230_07` appliquée sur PostgreSQL dans les deux slots.
L’audit des 15 tables métier retrouve toutes les lignes initiales, sans modification
ni suppression. La table de révision Alembic est contrôlée séparément.

| Données (inchangées) | Staging | Production |
| --- | --- | --- |
| Comptes | 16 | 16 |
| Phrases | 2 736 | 2 736 |
| Audios | 2 647 | 2 653 |
| Leçons / médias Learning | 5 / 5 | 8 / 8 |
| Segments / trous Learning | 123 / 65 | 213 / 105 |
| Progressions Learning | 1 | 4 |

Toutes les plages de 1 024 octets des médias publiés ont été vérifiées via le
proxy Play : HTTP 206 et empreintes identiques avant/après (5 staging, 8 production).
Les huit domaines publics répondent HTTP 200. Les lectures API exposent le champ
facultatif de jaquette et masquent les droits internes.

Navigateur isolé : une ancienne leçon staging et « An taouareg » en production
restent sur la jaquette après six secondes ; le clic « Start » ouvre l’exercice.
Le cadre et le bouton sont contenus à 390 × 844 et 1280 × 720. La lecture audio
est neutralisée pour ce contrôle du clic ; le transport média est vérifié par
les requêtes Range, sans prétendre à une écoute humaine intégrale.
Les 21 tests API/migration et le build Learning passent localement ; avertissement
CSS préexistant de 54,9 kB pour un budget de 52 kB.

Les valeurs des leçons OVH sont conservées : notamment « An taouareg » reste au
niveau B1 de la base production. Aucun titre, crédit, droit ou temps d’extrait
local n’a été injecté. Les références supplémentaires peuvent être renseignées
sur la leçon existante dans l’administration, sans réimporter la transcription.

## Sauvegardes et retour arrière

Sauvegardes privées vérifiées sur le VPS :
`/home/ubuntu/apps/keltiawave/shared/backups/play-cover-manual-start-preserve-lessons-2026-12-31/`.
Chaque slot contient PostgreSQL (index `pg_restore -l` vérifié), MinIO, backend_data
hors cache de modèles, sources précédentes, inspections/configurations privées,
empreintes avant/après, rapports HTTP et `SHA256SUMS`. Les archives gzip sont
validées. Les scripts opératoires `deploy-play.py` et `smoke-play.py` sont conservés
avec les sauvegardes. Aucun secret ou média utilisateur n’entre dans Git.

Les images précédentes sont conservées sous
`kw-rollback-play-{backend,learning}:{staging,production}-20261231`.
Pour revenir au code précédent, reprendre les fichiers Compose actifs du slot
(consignés dans son `state.json` privé), son `.env`, puis ajouter en dernier
`<sauvegarde>/<slot>/rollback-images.yml` et exécuter
`up -d --no-deps --no-build --wait backend learning`.
Conserver les volumes et la colonne nullable de métadonnées : aucune restauration
SQL ni downgrade Alembic n’est nécessaire pour ce retour arrière de code.

## Correctif : description masquée sur la jaquette

Révision `be13e0df0c626a20b8cc56ebe7c658b4a13ea0f4`, tag
`play-cover-hide-description-2026-12-31`, livrée ensuite sur staging et production.
Seul le front Learning est recréé : backend, schéma et données restent inchangés.
L’audit des 16 tables, révision Alembic comprise, ne trouve aucune ligne altérée
ou supprimée. Le navigateur public confirme que la description d’« An taouareg »
reste dans l’API mais ne figure plus dans la jaquette ; le bouton « Start » demeure.
Build Learning et contrôle de diff réussis.

Image identique dans les deux slots :
`sha256:bf39c8875e5ff2f5015720da0acefbeb075ec2fb1ceaca00d80b8177117053ba`.
Bundle `main-F7N32DAL.js`, SHA-256
`2aa27d5f26a584228f3ddca54fd462cf361bfe24cf8ca6cde22654ff8cb6f418`.
Les inspections, audits, rapports et surcharges d’images sont conservés dans
`shared/backups/play-cover-hide-description-2026-12-31/` sur le VPS ; les sauvegardes
complètes de la livraison précédente sont conservées. Pour revenir au front
précédent, ajouter le `rollback-images.yml` de ce correctif aux fichiers Compose
actifs puis `up -d --no-deps --no-build --wait learning`, sans toucher à la base.
