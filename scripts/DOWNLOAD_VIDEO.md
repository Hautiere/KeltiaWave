# Télécharger et préparer les sous-titres

Depuis le dossier `scripts` :

```bash
./prepare-medias.sh
```

Depuis la racine du dépôt : `./scripts/prepare-medias.sh`.
Les médias et sous-titres sont enregistrés dans `scripts/download`, exclu de Git.
Les mots restent entiers : un mot dépassant la largeur autorisée n'est pas coupé.

## Menu

Les choix **1 à 6, 18 et 19 téléchargent depuis une URL** ; les choix **7 à 12 traitent
les fichiers existants de `scripts/download`**, sans téléchargement ni backend.
Choisir un seul traitement dans le menu, puis un ou plusieurs fichiers lorsque
leur liste est proposée. Les choix **13 à 15** génèrent les sous-titres depuis
des médias existants ; les choix **20 et 21** permettent Vosk seul ou Whisper
seul sur MP3. Le backend local n'est utilisé que pour les transcriptions manquantes.

| Choix | Traitement |
| --- | --- |
| 1 | MP4 + SRT Vosk + SRT Whisper + SRT Whisper synchronisé avec Vosk |
| 2 | Télécharger un MP4 depuis une URL, sans sous-titres |
| 3 | MP4 + SRT Vosk et Whisper |
| 4 | Télécharger un MP3 depuis une URL, sans sous-titres |
| 5 | MP3 + SRT Vosk et Whisper |
| 6 | MP3 + SRT Vosk et Whisper + SRT Whisper synchronisé avec Vosk |
| 7 | Reformater un SRT Vosk existant |
| 8 | Reformater un SRT Whisper existant |
| 9 | Reformater Vosk et Whisper existants, avec les mêmes paramètres |
| 10 | Reformater le SRT Whisper synchronisé |
| 11 | Synchroniser un SRT Whisper existant avec sa référence Vosk |
| 12 | Convertir un MP4 déjà téléchargé en MP3 |
| 13 | MP4 existants → SRT Vosk + Whisper + Whisper aligné sur Vosk |
| 14 | MP4 existants → MP3 + SRT Vosk + Whisper + Whisper aligné sur Vosk |
| 15 | MP3 existants → SRT Vosk + Whisper + Whisper aligné sur Vosk |
| 16 | Supprimer les passages musicaux des MP3 existants avec YAMNet |
| 17 | Supprimer les passages musicaux des MP4 existants, image et son ensemble |
| 18 | MP3 depuis une URL + Vosk uniquement |
| 19 | MP3 depuis une URL + Whisper uniquement |
| 20 | MP3 existants → Vosk uniquement |
| 21 | MP3 existants → Whisper uniquement |

Les numéros 1 à 17 sont conservés. Les choix 18 et 19 sont affichés dans le
groupe des téléchargements ; les choix 20 et 21 dans celui des médias locaux.

## Reprise et étapes déjà terminées

Chaque étape manquante est traitée séparément. Le script affiche explicitement
**`Bypass`** pour celles dont le résultat est déjà présent :

- téléchargement et conversion : le média connu pour cette URL et ce format
  est réutilisé sans rappeler le téléchargeur ;
- transcription Vosk ou Whisper : un SRT non vide, de mêmes paramètres, est
  conservé sans extraction WAV ni appel au modèle correspondant ;
- Whisper Sync : un résultat non vide et au moins aussi récent que les sources
  Vosk/Whisper est conservé sans recalcul et sans créer de version supplémentaire.

L'index local caché `.prepare-downloads.json`, dans le dossier de téléchargement,
mémorise les médias terminés par URL et format. Il ne contient pas les URL en
clair et retrouve un fichier déplacé dans un sous-dossier si son nom est unique.
Sans entrée d'index, `yt-dlp` garde ses protections contre l'écrasement et le
post-traitement d'un média existant. Un fichier supprimé ou vide n'est pas réutilisé.

Par exemple : **18** pour télécharger et faire un premier tri Vosk, puis **6**
avec la même URL pour compléter Whisper et la synchronisation. Le MP3 et Vosk
seront bypassés. Pour un MP3 déjà dans `scripts/download`, utiliser **20**, puis
**15** pour compléter. Une relance entièrement à jour ne contacte pas le backend.

Si une source de synchronisation a changé, seule la synchronisation est
recalculée. Pour régénérer volontairement les transcriptions, utiliser le
générateur avec `--overwrite`. Le choix **11**, explicitement dédié à une nouvelle
synchronisation, continue de produire une nouvelle version.

Le choix 12 liste les MP4 de `scripts/download` (le dossier utilisé par les
téléchargements du script). Sélectionner un ou plusieurs numéros (`1,3,4`) pour créer les MP3 dans ce
même dossier. Le MP4 est conservé ; si le MP3 existe, un suffixe `-v2`, `-v3`,
etc. évite de l'écraser. Seul `ffmpeg` est nécessaire, sans backend ni URL.
Accès direct : `./scripts/prepare-medias.sh --convert-mp4` depuis la racine.

Les sélections de fichiers acceptent plusieurs numéros séparés par des virgules,
par exemple `1,3, 4`. Les doublons sont ignorés et une sélection invalide
est redemandée avant tout traitement. Pour le reformatage, les mêmes limites
sont appliquées à tous les fichiers sélectionnés.

Entrée sélectionne le choix 1. Les choix 1 à 6, 18 et 19 demandent l'URL.
Les choix 7 à 10 proposent les fichiers présents dans `download`, puis demandent
le nombre maximal de **caractères par ligne** et le nombre maximal de **lignes**.
Ils fonctionnent sans backend ni retranscription. Les fichiers déjà paramétrés
(`c35-l1`, etc.) sont aussi proposés. Le choix 9 associe les sources Vosk et
Whisper de même titre et de mêmes paramètres ; sinon les traiter séparément.

Le choix 11 propose les fichiers Whisper de `download`, puis retrouve la
référence Vosk de même titre. Il crée `whisper-sync-c35-l1-…srt` avec les
paramètres du fichier source (ou `c35-l1` pour un ancien nom sans paramètres).
Il fonctionne sans backend, sans téléchargement et conserve les originaux
et les synchronisations précédentes.

## Paramètres et noms

Les valeurs par défaut sont **35 caractères maximum par ligne et 1 ligne**.
La limite supplémentaire de mots est de 14 par sous-titre (`--max-words`).

Pour le choix 1 et une vidéo `Titre.mp4`, les quatre fichiers principaux sont :

```text
Titre.mp4
vosk-c35-l1-Titre.br.srt
whisper-c35-l1-Titre.br.srt
whisper-sync-c35-l1-Titre.br.srt
```

`whisper-sync` contient le **texte Whisper recalé avec Vosk**.
Le choix 6 produit la même série avec `Titre.mp3` à la place du MP4.
Les choix 3 et 5 produisent seulement les deux SRT non synchronisés.
Pour le reformatage, les noms reflètent les paramètres choisis, par exemple
`whisper-c20-l2-Titre.br.srt`. Un résultat déjà présent est conservé : le nouveau
prend un numéro, par exemple `whisper-c20-l2-v2-Titre.br.srt`.
Les paramètres sont remplacés dans le préfixe, sans les empiler.

Des fichiers auxiliaires sont aussi conservés : les réponses JSON des moteurs
(notamment les mots Vosk horodatés) et le rapport JSON de synchronisation.
Pour Resolve, importer les fichiers SRT ; les JSON servent au traitement et au suivi.
Les fichiers déjà existants ne sont pas renommés.

Les nouveaux téléchargements limitent le titre à 120 octets et l'identifiant à
32 octets, avec un plafond supplémentaire de 180 pour le nom du média. Cela
laisse de la place aux fichiers temporaires `.part` et aux préfixes des SRT,
notamment lorsque les liens MP3 directs ont un identifiant très long.

Pour les MP3 directs du programme Radio France **27756** (Keleier Breizh 6e30),
la date présente dans le lien donne un nom lisible :
`Keleier-2026-12-01-0630.mp3`. Le nom technique Radio France n'est pas répété.

## Options directes

Placer les options avant l'URL éventuelle :

```bash
./prepare-medias.sh --subtitles --max-chars 35 --max-lines 1
./prepare-medias.sh --srt "https://youtu.be/VIDEO_ID"
./prepare-medias.sh --mp4 "https://youtu.be/VIDEO_ID"
./prepare-medias.sh --mp3-subtitles "https://youtu.be/VIDEO_ID" "/chemin/mes fichiers"
./prepare-medias.sh --mp3-vosk "https://exemple.fr/episode"
./prepare-medias.sh --mp3-whisper "https://exemple.fr/episode"
./prepare-medias.sh --local-mp3-vosk
./prepare-medias.sh --local-mp3-whisper
```

`--subtitles`, `--srt`, `--mp4`, `--mp3`, `--mp3-srt`, `--mp3-subtitles`
correspondent respectivement aux choix 1, 3, 2, 4, 5, 6.
`--mp3-vosk`, `--mp3-whisper`, `--local-mp3-vosk`, `--local-mp3-whisper`
correspondent aux choix 18, 19, 20, 21. `--engine vosk|whisper|both` permet aussi
de choisir les moteurs des modes de transcription ; un moteur seul désactive
l'alignement automatique de ces modes.
Une URL sans mode explicite télécharge le MP4 seul.
Sans mode ni URL, le menu est affiché. Des paramètres explicitement fournis
(`--max-chars`, `--max-lines`) sont transmis aux choix de reformatage sans
redemander les valeurs déjà renseignées.

## Dépendances et backend

Pour un lecteur Vimeo intégré à Brezhoweb, fournir l'URL Vimeo et son origine :

```bash
./prepare-medias.sh --mp4 --referer "https://www.brezhoweb.bzh/" "https://player.vimeo.com/video/1232043714"
```

L'option `--referer` est aussi compatible avec les modes de transcription.

Installer les dépendances sur macOS :

```bash
brew install yt-dlp ffmpeg
```

Python 3.10+ et `curl` sont nécessaires pour les traitements SRT, sans paquet
Python supplémentaire. Les transcriptions utilisent le backend KeltiaWave local
sur `http://127.0.0.1:8100`, avec les modèles **bretons Vosk et Whisper**.
Démarrer Docker Desktop puis, depuis `scripts`, `./start-docker.sh --no-browser`.
Le téléchargement seul, la synchronisation et le reformatage ne nécessitent
pas de backend. L'extraction du MP3 utilise ffmpeg.

Le téléchargement montre un pourcentage. Le backend ne fournit pas de
pourcentage de transcription : seul le moteur en cours est affiché.
Une émission longue peut prendre plusieurs minutes à traiter.

Le script télécharge une seule vidéo, sans playlist, et conserve les médias
existants. Le MP4 assemble sans réencodage la vidéo MP4 avec l'audio M4A,
ou l'audio MP4 annoncé par certains lecteurs Vimeo.
Les échecs de transcription laissent les fichiers déjà créés disponibles et
arrêtent l'enchaînement avant la synchronisation.

En cas d'évolution de YouTube : `brew upgrade yt-dlp`.
L'erreur `a.addOnDisposeCallback is not a function` est un
[problème corrigé dans yt-dlp 2026.11.23](https://github.com/yt-dlp/yt-dlp/issues/18123).
Les options de téléchargement sont décrites dans la
[documentation yt-dlp](https://github.com/yt-dlp/yt-dlp#usage-and-options).

## Commandes individuelles

Depuis `scripts`, sans téléchargement :

```bash
python3 generate-video-subtitles.py --max-chars 35 --max-lines 1
python3 generate-video-subtitles.py --mp3-only --engine vosk
python3 generate-video-subtitles.py --mp3-only --engine whisper
python3 synchro-whisper-vosk.py
python3 reformat-srt.py
```

Le générateur accepte aussi le chemin d'un MP4 ou MP3 et `--api-url` pour
changer de backend. Il conserve les SRT existants de mêmes paramètres ;
`--overwrite` permet de les régénérer et relance les transcriptions.

Le synchroniseur accepte le chemin du SRT Whisper et `--vosk` pour préciser
sa référence. Il retrouve aussi les anciens noms avec espaces ou majuscules.
Il préfère un JSON Vosk de mêmes paramètres, sinon utilise une référence de
même titre. Les temps des mots sont estimés si seul le SRT Vosk est disponible.
Il utilise les paramètres du nom source, ou `c35-l1` pour un ancien nom, sauf
options explicites `--max-chars` / `--max-lines`.
Les suites de mots similaires servent d'ancrages dans une fenêtre de 30 secondes
(`--window`). Sans assez de correspondances, les temps Whisper restent conservés.
Le rapport décrit les segments d'entrée avant le redécoupage final.

Le reformatage accepte également un chemin direct :

```bash
python3 reformat-srt.py "download/whisper-sync-c35-l1-Titre.br.srt" --max-chars 30 --max-lines 2
```

Il conserve le texte et découpe chaque segment dans sa plage temporelle, au
prorata des mots. Il ne regroupe pas les petits segments quand on augmente la
largeur. Les résultats existants sont conservés.

## Utiliser dans DaVinci Resolve

Les temps SRT sont relatifs au début du média : placer les sous-titres au début
du clip, en tenant compte du timecode de la timeline. Une URL avec `t=68s`
ne découpe pas le téléchargement : le média reste complet.
Vérifier le texte et le calage à l'écoute, particulièrement pour les émissions
bilingues traitées ici en breton et les temps répartis proportionnellement.

## Vérification locale

```bash
python3 -B -m unittest discover -s scripts/tests -p 'test_*.py' -v
```

Les tests du menu simulent le téléchargement, ffmpeg et le backend dans
un dossier temporaire ; ils ne téléchargent ni ne transcrivent de vrais médias.

## Sous-titres depuis des MP4 existants

Choisir **13**, puis les numéros des MP4 de `scripts/download` (ex. `1,3,4`).
Le script génère Vosk puis Whisper, puis aligne Whisper sur Vosk pour chaque MP4.
Il conserve les MP4 et réutilise les SRT déjà présents avec les mêmes paramètres.
Un SRT aligné déjà à jour est bypassé ; une nouvelle version est créée seulement
si nécessaire. Si la génération
échoue pour un fichier, son alignement est ignoré et les suivants sont traités.
Le backend local doit être démarré ; aucun téléchargement ni `yt-dlp` requis.

```bash
bash scripts/prepare-medias.sh --local-subtitles
bash scripts/prepare-medias.sh --local-subtitles --max-chars 35 --max-lines 1
```

## Transcription des MP3 existants

Choisir **15**, puis les numéros des MP3 de `scripts/download`, y compris dans
ses sous-dossiers (ex. `1,3,4`). Le traitement suit le même enchaînement que
pour les MP4 : **Vosk → Whisper → Whisper Sync**, aligné sur les temps Vosk.
Les SRT et réponses JSON sont enregistrés à côté du MP3 source. Le MP3 et les
transcriptions existantes sont conservés ; une relance conserve aussi le SRT
synchronisé s'il est à jour. Le backend local est nécessaire uniquement pour les
transcriptions manquantes, sans téléchargement.

```bash
bash scripts/prepare-medias.sh --local-mp3-subtitles
bash scripts/prepare-medias.sh --local-mp3-subtitles --max-chars 35 --max-lines 1
```

Pour traiter directement un chemin MP3 :

```bash
python3 scripts/generate-video-subtitles.py "/chemin/mon audio.mp3" --mp3-only --align
```

## Supprimer les passages musicaux des MP3 et MP4

Les choix **16 (MP3)** et **17 (MP4)** utilisent `remove-music-batch.py`, le
script de démonstration YAMNet. Ils proposent une sélection multiple dans
`scripts/download` et ses sous-dossiers, sans restriction sur le nom des médias.
Le script utilise automatiquement `scripts/.venv-music/bin/python` lorsqu'il
existe ; sinon Python 3 doit disposer de TensorFlow et TensorFlow Hub.
`ffmpeg` est nécessaire, mais pas le backend KeltiaWave. Le modèle YAMNet
peut être téléchargé à sa première utilisation s'il n'est pas déjà en cache.

```bash
bash scripts/prepare-medias.sh --remove-music-mp3
bash scripts/prepare-medias.sh --remove-music-mp4
```

Les réglages testés sont conservés : détection de musique dominante sans parole,
passages d'au moins **10 secondes**, avec **1 seconde conservée à chaque bord**.
Les passages sont retirés et le reste est recollé ; ce traitement ne sépare pas
une musique de fond de la voix. Pour les MP4, l'image et le son sont coupés aux
mêmes temps puis réencodés en H.264/AAC.

Les originaux sont conservés. Les résultats restent à côté des sources :
`Titre-sans-musique.mp3` ou `Titre-sans-musique.mp4`, avec un rapport des coupes
et une correspondance des anciens et nouveaux temps. Les rapports portent les
noms `Titre-sans-musique.json` (MP3) et `Titre-sans-musique.mp4.json` (MP4), pour
permettre les deux formats dans un même dossier. Les résultats déjà présents
sont ignorés, et les fichiers `*-sans-musique` ne sont pas retraités.

La durée change après les coupes : générer les transcriptions et les SRT depuis
le fichier **sans musique** pour obtenir des temps correspondant à celui-ci.
Sans l'option `--interactive`, le traitement historique de
`remove-music-batch.py --directory DOSSIER` reste limité aux MP3 d'origine nommés
`BreizhStorming-AAAA-MM-JJ-NNNN.mp3`.

## MP3 et transcriptions des MP4 classés par aventure

Le choix **14** sélectionne les MP4 dans `scripts/download` et tous ses
sous-dossiers. Pour chaque sélection, il extrait le MP3 puis génère les SRT
Vosk et Whisper et leur synchronisation. Les résultats restent à côté du MP4.
Les MP3 et SRT existants sont conservés. Le backend local est nécessaire pour
les transcriptions ; le MP3 reste disponible même si le backend est arrêté.
Les choix 12 et 13 parcourent également les sous-dossiers.
