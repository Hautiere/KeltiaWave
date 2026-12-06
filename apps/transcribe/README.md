# KeltiaWave Transcribe frontend

Frontend Angular autonome pour la transcription de fichiers audio et vidéo.

```bash
./scripts/start-backend.sh
./scripts/start-transcribe.sh
```

Interface : `http://127.0.0.1:4500`
API commune : `http://127.0.0.1:8100/api/transcribe`

Déploiements publics :

- production : `https://transcribe.keltiawave.com` ;
- staging : `https://transcribe.staging.keltiawave.com`.

Le domaine historique `transcription.keltiawave.com` reste compatible.

## Fonctionnement

- sélection d'interface `FR / EN / BR / CY` ;
- transcription bretonne rapide avec Vosk sélectionnée par défaut ;
- transcription de qualité avec Whisper pour le breton et le gallois ;
- progression distincte du chargement du fichier et estimation du traitement ;
- estimation partagée et persistante côté serveur, adaptée automatiquement à
  la machine locale ou OVH dès la première transcription de chaque navigateur ;
- indicateur animé pendant le travail ;
- résultat éditable et téléchargeable ;
- lien **Autres outils** vers `https://keltiawave.bzh`.

Sur ordinateur, la page occupe la fenêtre sans scrollbar globale. Le footer
commun KeltiaWave reste visible et reprend l'adresse Hautiere prod, la signature
**Brezhoneg gant Fañch** et l'adresse de contact.

Gallois : **W2V · Rapide** utilise le modèle serveur local `wav2vec2-cy` ; **Whisper · Qualité** reste disponible. W2V est un traitement de fichier CTC (sans KenLM), pas du Live. Détails : [backend Transcribe](../../backend/app/transcribe/README.md). Le serveur de développement utilise `proxy.conf.json` pour garder les requêtes sur la même origine.

## Interface web — 7 novembre 2026

Un bandeau commun aux outils présente les trois drapeaux et un conseil : breton
et gallois sélectionnables, cornique grisé. L’aide discrète suit le modèle choisi
et se place sous son bouton. Le bouton de transcription est pleine largeur.
Le résultat propose téléchargement du texte et email (ouverture du logiciel de
messagerie), avec les mêmes icônes que Record.

## Limite des fichiers et modification protégée

Limite de fichier pilotée par le backend : 2 Gio (2048 Mio) par défaut en local, 200 Mio sur OVH. En local, définir `MAX_FILE_SIZE_MB=2048` dans le `.env` racine, puis relancer le backend. Le compose local utilise cette valeur par défaut et un Nginx adapté pour Transcribe ; le compose OVH conserve 200 Mio.

`GET /api/upload-limits` expose uniquement la limite effective et son plafond (Mio).
`PUT /api/upload-limits` avec `Authorization: Bearer <jeton administrateur>` et
`{"max_file_size_mb": 512}` modifie la limite sans redémarrage. Les autres comptes
ne peuvent pas la modifier. Valeur entière positive, au plus `MAX_FILE_SIZE_MB` :
ce plafond reste à 200 sur OVH. Le réglage concerne les uploads audio utilisant
le contrôle partagé (Transcribe, Record, Subtitles et Live), pas les vidéos Learning.
Transcribe lit la limite au chargement ; recharger sa page après une modification.
Le réglage est stocké dans `data/upload-limits.json` (volume Docker `backend_data`),
chemin personnalisable via `UPLOAD_LIMIT_SETTINGS_PATH`. La limite Nginx reste
un plafond indépendant ; le Nginx local Transcribe accepte déjà 2 Gio.

## Longues transcriptions et suivi Whisper

Pour les longues transcriptions locales, `deploy/nginx-app.local.conf` attend
jusqu’à 6 heures sans réponse du backend (au lieu de 15 minutes). Après modification,
valider puis recharger Nginx dans le service `transcribe` ; aucun redémarrage du
backend n’est nécessaire. Garder l’onglet ouvert pendant le traitement. Une erreur
504 ne garantit pas l’arrêt du calcul backend ; éviter les relances répétées.

Whisper dans Transcribe utilise désormais `POST /api/transcribe/jobs?lang=br|cy`
puis `GET /api/transcribe/jobs/{job_id}` toutes les 3 secondes. Les anciennes
routes synchrones restent disponibles pour les autres clients. Deux tâches au
maximum sont acceptées par processus, dont une en attente ; le calcul Whisper
reste séquentiel. Les résultats sont conservés 24 h dans
`data/transcription-jobs` (`TRANSCRIPTION_JOBS_PATH` pour changer le chemin),
puis supprimés lors d’un accès ou d’une nouvelle soumission. Les fichiers d’entrée
sont supprimés à la fin du calcul. Les identifiants aléatoires donnent accès aux
résultats : ne pas les partager. Après une coupure, sélectionner le même fichier
et relancer dans le même onglet reprend le suivi sans nouvel envoi. Un redémarrage
du backend interrompt les tâches en cours ; les résultats terminés restent lisibles.
Cette file locale suppose un seul processus backend.

Les nouvelles routes retournent `202` et `job_id` à la création, puis un état
`processing`, `completed` (avec `result`) ou `failed` (avec `error`) au suivi.
Une file pleine répond `429`, un modèle indisponible `503` ; un identifiant
absent ou expiré répond `404`. Le résultat et l’état sont persistés, mais la
file de calcul ne survit pas à un redémarrage : une tâche interrompue est
signalée `failed` lors de sa consultation. Le suivi courant est mémorisé dans
`sessionStorage` ; fermer l’onglet perd cette mémorisation. Il n’existe pas de
reprise d’un upload partiel : si l’envoi échoue avant réception du `job_id`,
il doit être recommencé. Le timeout Nginx de 6 h ne remplace pas ce suivi.

Ces évolutions ont été activées uniquement en Docker local. Le transfert des
sources/bundles dans un conteneur ne met pas à jour son image : une recréation
avec une ancienne image peut les perdre. Reconstruire les images depuis ces
sources avant une recréation durable ; aucun déploiement OVH n’a été effectué.
