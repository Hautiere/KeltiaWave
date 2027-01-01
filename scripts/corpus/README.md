# Utiliser les scripts corpus

Ce dossier regroupe les outils de préparation des phrases et références audio
de KeltiaWave, notamment pour Komz et Listen : rechercher un enregistrement
Common Voice, préparer des lots à relire, proposer un classement et importer
des phrases éditoriales.

Les scripts ne téléchargent pas les corpus Common Voice : ceux-ci doivent déjà
être disponibles localement. Les propositions de thèmes, traductions ou niveaux
doivent être relues avant publication ; les votes Common Voice ne remplacent
pas une écoute de validation.

## Démarrer

Exécuter les commandes ci-dessous depuis la **racine du dépôt KeltiaWave**,
avec Python 3.10 ou plus récent. Ces outils utilisent la bibliothèque standard
Python et leurs modules voisins : aucune installation par pip n'est nécessaire.

Pour afficher toutes les options d'un script :

```bash
python3 scripts/corpus/find_phrase.py --help
```

Les chemins par défaut désignent principalement le dépôt de données voisin :

```text
keltiawave/                   # dossier parent commun
├── keltiawave/               # ce dépôt, avec scripts/corpus/
└── datasets/
    ├── br/                  # validated.tsv et clips/ bretons
    ├── cy/                  # corpus gallois
    ├── keltiawave_commonvoice_phrases_classees.csv
    └── exports/             # résultats de préparation
```

Certains traitements utilisent aussi `clip_durations.tsv` dans le dossier du
corpus. Préciser `--dataset`, `--input` ou `--output` selon le script pour
utiliser d'autres chemins. Les fichiers de sortie peuvent être remplacés lors
d'une nouvelle exécution : choisir un nom distinct pour conserver une version.

## Rechercher un audio breton

```bash
python3 scripts/corpus/find_phrase.py "Petra eo da anv ?"
python3 scripts/corpus/find_phrase.py "Petra eo da anv ?" --all
```

La recherche porte sur une phrase exacte dans `../datasets/br/validated.tsv`.
Le résultat affiche le meilleur enregistrement selon le classement des votes,
son chemin local et ses métadonnées. `--all` affiche les autres voix disponibles.
Le script ne copie ni ne publie les audios.

## Extraire un thème

```bash
python3 scripts/corpus/extract_theme.py \
  --theme "👨‍👩‍👧 Famille" \
  --output ../datasets/exports/famille.csv
```

Utiliser le libellé du thème présent dans le CSV classé. Le script rapproche
les phrases de Common Voice et exporte les références audio dans un CSV.
Sans `--output`, il choisit un nom dérivé du thème dans `../datasets/exports/`.
Avant un import avec `push_phrases.py`, compléter notamment le niveau et
vérifier les colonnes attendues dans [PUSH_PHRASES.md](PUSH_PHRASES.md).

## Préparer des lots Common Voice à relire

```bash
python3 scripts/corpus/preview_theme_migration.py
python3 scripts/corpus/prepare_common_voice_1000.py
python3 scripts/corpus/split_common_voice_theme_batches.py --count 50
```

Ces commandes ont des rôles distincts :

| Script | Utilisation et résultat |
| --- | --- |
| `preview_theme_migration.py` | Propose une migration des anciens thèmes dans `../datasets/exports/preview_themes_komz.csv`, sans modifier le CSV source. |
| `prepare_common_voice_1000.py` | Prépare une file de relecture de 1 000 phrases demandées dans `common_voice_1000_editorial_review.csv`. Utilise le corpus breton, le CSV classé et le lot pilote `backend/data/common_voice_selected_50.csv`. Options : `--classified`, `--dataset`, `--pilot`, `--output`, `--count`. |
| `split_common_voice_theme_batches.py` | Répartit la file de relecture en lots par thème dans `common_voice_theme_batches/`. `--count` vaut 50 par défaut ; `--min-up-votes` vaut 2. |
| `prepare_komz_additions.py` | Prépare 50 ajouts par thème en excluant les textes déjà présents. Nécessite `--existing` (JSON contenant une liste de textes), `--choices` (CSV séparé par `;`, colonnes `phrase_br` et `theme_propose`) et `--output`. |

Ces traitements préparent des fichiers locaux ; ils n'importent pas les lots
dans la base de données. Le nombre retenu dépend des candidats disponibles.

## Proposer des sous-domaines

Avec le front corpus local démarré sur le port 4200 et son proxy API :

```bash
python3 scripts/corpus/export_subdomain_review.py \
  --base-url http://127.0.0.1:4200 \
  --output ../datasets/exports/subdomains_review.csv

python3 scripts/corpus/propose_subdomains.py \
  ../datasets/exports/subdomains_review.csv \
  ../datasets/exports/subdomains_proposals.csv
```

L'export lit les phrases bretonnes disposant d'au moins un audio approuvé.
Pour travailler sans serveur, fournir `--phrases-json` et `--audios-json`,
contenant les réponses enregistrées de `/api/phrases/` et
`/api/audios/?status=approved`.

Le second script propose des sous-domaines à partir de mots-clés et signale
les cas ambigus ou sans correspondance. Aucun des deux ne modifie le serveur.

## Préparer des références galloises

```bash
python3 scripts/corpus/prepare_welsh_100.py
```

Cette commande prépare une archive ZIP depuis `../datasets/cy`, par défaut
`../datasets/exports/common_voice_cy_100.zip`. `--per-theme N` permet de demander
N références par thème au lieu du lot historique de 100 ; `--preserve` accepte
un manifeste JSON précédemment importé.

`prepare_welsh_enrichment.py` enrichit un manifeste avec des traductions et
des propositions de métadonnées, sans écrire en base :

```bash
python3 scripts/corpus/prepare_welsh_enrichment.py \
  chemin/manifest.json chemin/translations.json \
  --output ../datasets/exports/welsh_enriched.json
```

Les chemins d'entrée ci-dessus sont à remplacer par vos fichiers. Le format
des JSON doit correspondre aux structures attendues par la fonction `prepare`
du script ; ce ne sont pas de simples listes de traductions libres.
L'option `--overrides` accepte un fichier JSON de corrections éditoriales.

## Importer des phrases sur le serveur

Commencer par une simulation locale, sans accès réseau :

```bash
python3 scripts/corpus/push_phrases.py \
  scripts/corpus/examples/vie_quotidienne.exemple.csv --dry-run --offline
```

Le fichier d'exemple contient des propositions de démonstration non validées.
Le CSV d'import doit fournir `phrase_br`, `theme` et `niveau`. L'import porte
sur les phrases et leurs métadonnées ; il ne transfère pas les fichiers audio.

Par défaut, `push_phrases.py` simule les créations. Sans `--offline`, il lit
l'API pour rechercher les doublons. Seul `--apply` autorise des créations
réelles, avec un token enseignant ou administrateur. Définir la cible avec
`KELTIAWAVE_API_URL` et le token avec `KELTIAWAVE_API_TOKEN`, sans les inscrire
dans un fichier versionné. Valider le lot et la cible avant tout import réel.

Le contrat CSV, l'authentification, les doublons et les erreurs sont détaillés
dans [PUSH_PHRASES.md](PUSH_PHRASES.md).

## Fichiers de support

- `common_voice.py` est un module partagé de lecture et classement, pas une commande.
- `examples/` contient les exemples CSV.
- `tests/` contient les tests du client d'import, exécutables sans serveur :

```bash
python3 -B -m unittest discover -s scripts/corpus/tests -p 'test_push_phrases.py' -v
```
