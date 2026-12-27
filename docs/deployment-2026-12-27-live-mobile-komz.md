# Livraison Live mobile, transcription Komz et pause des inscriptions

Tag prévu : `live-mobile-microphone-komz-registration-pause-2026-12-27`.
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

## Vérifications avant livraison

- 15 tests du front Live, dont microphone sans partage d’écran et refus de permission.
- 8 tests de transcription Komz (provisoire/final, audio PCM, partage de requête,
  réponses tardives, saturation réseau, réessai, langue galloise).
- 25 tests backend Live/Vosk/W2V ; test API de suspension des inscriptions et
  test de modification du profil existant.
- Compilation ciblée Corpus et Live ; avertissement connu Corpus sur le chemin
  de `/assets/mobile-tools.css`, fichier copié par la configuration des assets.

## Déploiement ciblé prévu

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
