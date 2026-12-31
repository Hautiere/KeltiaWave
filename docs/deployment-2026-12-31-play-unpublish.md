# Livraison Play — dépublication réversible — 31 décembre 2026

Révision applicative : `a464a131c7ea11135f6f53ab4b339010c06c2205`.
Tag : `play-unpublish-preserve-lessons-2026-12-31`.
Livraison effectuée sur staging puis production, sans import de données locales.

## Comportement

Administration → Leçons enregistrées → sélectionner une leçon publiée → **Dépublier**.
La leçon passe en brouillon : son ID, ses contenus, traductions, trous, variantes,
jaquette, médias et progressions sont conservés. Elle disparaît du catalogue
apprenant, et ses médias ne sont plus accessibles publiquement. Elle reste dans
la liste admin et peut être modifiée puis republiée sous le même ID. Le formulaire
reste intact ; la dépublication ne sauvegarde pas implicitement ses modifications.
L’action admin utilise `POST /api/learning/lessons/{id}/unpublish` ; aucune migration.
Les statuts locaux et OVH restent indépendants. Aucune vraie leçon n’a été dépubliée
pour tester ou livrer cette fonction.

## Périmètre technique

Le front Learning est construit depuis l’archive du tag poussé. Le backend reprend
l’image active de la livraison des jaquettes, avec uniquement
`backend/app/learning/routes.py` remplacé par le fichier du tag. Les dépendances et
les autres modules du backend restent ceux déjà validés sur OVH. Le Compose actif
de chaque slot, ses secrets et la protection des comptes sont conservés, avec une
surcharge des deux images. Aucun changement de Caddy ni remplacement de volume.
Les marqueurs `DEPLOYED_BACKEND_*` et `DEPLOYED_LEARNING_*` identifient cette livraison
partielle ; les autres marqueurs ne sont pas modifiés.

| Service | Image identique sur staging et production |
| --- | --- |
| backend | `sha256:babd6212c6d9765a156ad931c7247fff890ce2e67ff986b1b83315d829457c92` |
| learning | `sha256:943ff0309a7ab80989b30de53820f5823624c2744d5bf9105cbe85d821293447` |

Bundle public `main-3GZOBZXM.js`, SHA-256
`e203db9108948473949fd3f8e53828ea685d6afa871df81406a83bf4ef56bd92`,
identique au bundle de l’image validée sur staging.

## Contrôles

- 25 tests API/migration réussis : contrôle admin, retrait du catalogue, accès aux
  médias, conservation des contenus et progressions, republication et répétition
  de l’action. Build Learning réussi ; avertissement CSS connu (54,98 kB / 52 kB).
- Audit des 16 tables dans chaque slot : aucune ligne modifiée, supprimée ou ajoutée.
  Staging conserve 5 leçons, 5 médias, 1 progression ; production conserve 8 leçons,
  8 médias, 4 progressions, 213 segments et 105 trous.
- Les médias publiés conservent leurs plages HTTP 206 de 1 024 octets et leurs
  empreintes : 5 médias staging, 8 production.
- La nouvelle route renvoie 401 sans authentification, via le proxy Play dans les
  deux slots et via le domaine public. Les tests isolés confirment 403 pour l’apprenant.
- Les huit domaines publics répondent HTTP 200 ; ports, variables d’environnement
  et montages des services ciblés sont inchangés. Les 44 autres conteneurs conservent
  leur identifiant ; seul un rechargement Nginx actualise leur adresse backend.
- Le scénario navigateur admin utilise une leçon simulée, sans mutation de données
  OVH : bouton contenu à 390 et 1280 px, badge Brouillon, retrait du catalogue et
  modifications de formulaire conservées.

## Sauvegardes et retour arrière

Dossier privé VPS :
`/home/ubuntu/apps/keltiawave/shared/backups/play-unpublish-preserve-lessons-2026-12-31/`.
Pour chaque slot : dump PostgreSQL, MinIO, backend_data hors cache de modèles,
source antérieure, inspection/configuration, empreintes avant/après, rapports HTTP
et `SHA256SUMS`. Archives gzip et index `pg_restore -l` vérifiés. Les scripts
opératoires sont conservés sur le serveur ; aucun secret ou média utilisateur dans Git.

Les images précédentes sont conservées sous
`kw-rollback-unpublish-{backend,learning}:{staging,production}-20261231`.
Pour revenir au code précédent, reprendre les fichiers Compose actifs du slot
(consignés dans `state.json` privé), son `.env`, puis ajouter en dernier
`<sauvegarde>/<slot>/rollback-images.yml` et exécuter
`up -d --no-deps --no-build --wait backend learning`. Recharger Nginx sur les autres
fronts pour actualiser l’adresse du backend si celui-ci est recréé.
Conserver les volumes et la base ; aucun downgrade ou import SQL n’est nécessaire.
Les leçons dépubliées volontairement après livraison restent des brouillons,
même après retour au code précédent.
