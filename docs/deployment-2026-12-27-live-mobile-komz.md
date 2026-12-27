# Livraison Live mobile, transcription Komz et pause des inscriptions

Tag livré : `live-mobile-microphone-komz-registration-pause-2026-12-27`.
Branche : `release/live-mobile-komz-registration-2026-12-27`.
Base : `73e7f0967973e57a0bf491e2c435cc87d6c709df`, révision backend/Corpus/Live active sur OVH avant cette livraison.

## Périmètre

- Live : bouton de la vue mobile au microphone ; sélection d’application/onglet
  conservée sur ordinateur ; autorisation explicite et consignes FR/EN/BR/CY.
- Komz : transcription visible par défaut sous le micro, mots provisoires en
  direct, transcription complète à l’arrêt partagée avec l’analyse. Les erreurs
  du direct ne doivent pas empêcher l’enregistrement ni sa reconnaissance finale.
- Inscriptions publiques suspendues dans les formulaires et dans l’API (403),
  avec explication et lien vers la page de commentaires. Connexion des comptes
  existants et création de comptes par les administrateurs conservées.

Les changements backend antérieurs sur les tâches de transcription et les
limites d’upload, présents sur la branche de développement, sont exclus.
Le portail conserve sa livraison du 21 décembre. Scripts média locaux, fichiers
utilisateur et éléments graphiques indépendants ne sont pas inclus.

## Vérifications de la livraison

- 15 tests du front Live, dont microphone sans partage d’écran et refus de permission.
- 8 tests de transcription Komz (provisoire/final, audio PCM, partage de requête,
  réponses tardives, saturation réseau, réessai, langue galloise).
- 25 tests backend Live/Vosk/W2V ; test API de suspension des inscriptions et
  test de modification du profil existant.
- Compilation ciblée Corpus et Live ; avertissement connu Corpus sur le chemin
  de `/assets/mobile-tools.css`, fichier copié par la configuration des assets.

## Déploiement ciblé

Archive issue du tag poussé, sans fichiers locaux non suivis. Sauvegardes privées
PostgreSQL, MinIO, backend_data hors cache de modèles, sources/configurations,
Caddy et empreintes des lignes existantes. Images précédentes gardées pour retour arrière.

Construire les deux fronts et une image backend conservant les dépendances de
l’image précédente. Valider sur staging, puis promouvoir les mêmes images sur
production. Utiliser les secrets, ports et volumes propres à chaque slot, avec
l’override `production-preserve-users.yml`. Mettre à jour uniquement backend,
corpus et live ; aucune copie de données ni bascule de Caddy.

Contrôler la santé, les assets, le refus d’inscription, les capacités et le
WebSocket via les origines publiques, les médias et la conservation des données.
Marqueurs de révision spécifiques aux services modifiés ; ne pas réétiqueter les
services non modifiés.

## Limite de validation

Un essai physique sur téléphone reste nécessaire pour l’audibilité d’un son
émis par le même appareil et le maintien du microphone en arrière-plan. Les tests
automatiques ne constituent pas une validation iPhone/Android réelle.

## Résultat sur OVH

Livraison effectuée le 27 décembre 2026, staging puis production, au commit
`48d634f12b8a2bbad32bb8b90c1a922b42274101`. Le tag annoté reste attaché à ce
commit de code ; le présent compte rendu est un commit documentaire ultérieur.

Les 50 tests ciblés passent (15 Live, 8 Komz, 27 backend). Corpus et Live ont été
construits sur OVH depuis l’archive du tag. Les images sont strictement identiques
dans les deux slots :

| Service | Identifiant d’image |
|---|---|
| backend | `sha256:c84b2415ade1e2730e1e4cbe5dae4f69583acb926112ba487df9f93c35f859c3` |
| corpus | `sha256:a740b0dcdc0a0aadd484067c7f83efa96573e0216782c365cf592ec0a3438f0b` |
| live | `sha256:92a5366d630fc3bc99aa10c4675b60f3ded0d07d2f9fdea272015665a3ae94f4` |

- Les six conteneurs ciblés sont sains ; les autres conteneurs ont conservé leur identifiant.
- Audit des 16 tables dans chaque slot : aucune ligne initiale modifiée ou supprimée.
- Production conservée : 16 comptes, 2 736 phrases, 2 653 audios, 7 leçons et 7 vidéos.
- Les routes d’inscription renvoient 403 via les fronts ; le lien public de commentaires répond.
- Huit domaines publics répondent en HTTP avec accès API fonctionnel ; les bundles publics
  Komz et Live sont identiques aux fichiers des images taguées.
- WebSocket vérifié via Nginx en staging et production, puis via WSS public sur
  `live.keltiawave.com` et `komz.keltiawave.com` : ready, PCM silencieux, stop et done.
- Lecture de 1 024 octets vérifiée sur un audio et une vidéo publics existants.
- Caddy inchangé ; ni copie de base ni import de corpus. Les configurations critiques
  de connexion aux données, clés et SMTP ont été comparées sans les afficher.

Sauvegardes privées :
`/home/ubuntu/apps/keltiawave/shared/backups/live-mobile-microphone-komz-registration-pause-2026-12-27/`.
Chaque slot contient le dump PostgreSQL, MinIO, backend_data hors cache de modèles,
les sources antérieures, les inspect/configurations privées, les empreintes des
lignes et les rapports. Archives gzip et signature du dump vérifiées ; SHA256SUMS
conservés sur le serveur. Les scripts opératoires sont archivés dans ce dossier.

Les marqueurs `DEPLOYED_BACKEND_*`, `DEPLOYED_CORPUS_*` et `DEPLOYED_LIVE_*`
dans `releases/staging` et `releases/production` identifient cette livraison
partielle ; les marqueurs globaux et ceux du portail ne sont pas réécrits.

Pour revenir en arrière, utiliser les mêmes fichiers Compose de chaque slot,
son `.env` et l’override privé `<sauvegarde>/<slot>/rollback-images.yml`, puis
`up -d --no-deps --no-build --wait backend corpus live`. Les images précédentes
sont conservées sous `kw-rollback-<service>:<slot>-20261227`. Aucune restauration
SQL n’est nécessaire pour un retour arrière du code de cette livraison.

Le test au microphone sur un téléphone physique reste à faire par l’utilisateur.
L’écoute de YouTube sur le même téléphone, après passage en arrière-plan, n’est
pas garantie par la validation technique ci-dessus.
