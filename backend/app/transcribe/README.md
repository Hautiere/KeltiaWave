# Transcribe : W2V gallois et tâches Whisper

`wav2vec2.py` charge `backend/models/wav2vec2-cy` (ou `W2V_CY_MODEL_PATH`, sous `MODELS_ROOT` en Docker). Installer `requirements.txt` + `requirements-prosody.txt` pour les dépendances Torch/Transformers. Les poids et données du modèle restent exclus de Git.

POST `/api/transcribe/transcribe_w2v_wel_metrics`, multipart `audio_file`. Normalisation FFmpeg mono PCM16 16 kHz, modèle Safetensors en lecture locale uniquement, calcul CPU en tâche de fond sérialisée. Fenêtres utiles 16 s avec 2 s de contexte ; identifiants CTC assemblés avant décodage glouton. Le KenLM fourni n’est pas utilisé. Ce point d’entrée produit un segment global, sans horodatages fins. Live réutilise le modèle avec des blocs utiles de 4 s et 1 s de contexte, via `backend/app/live/wav2vec2_stream.py` ; les mots CTC sont assemblés entre blocs.

Réponse compatible Transcribe : `filename`, `text`, `segments`, `metrics` (`engine=wav2vec2`, `lang=cy`, `model_id=wav2vec2-cy`, `decoder=greedy-ctc`). `/estimate?lang=cy&mode=fast` utilise une calibration séparée `wav2vec2:cy`. Configuration initiale RTF : `TRANSCRIPTION_DEFAULT_RTF_W2V_CY`, ajustée après mesures.

Tests : `backend/.venv/bin/python -m pytest backend/tests/test_wav2vec2.py backend/tests/test_transcription_calibration.py -q`. Vérification réelle à compléter avec de la parole galloise : le test technique sur silence vérifie le chargement, pas l’exactitude de reconnaissance.

Docker installe explicitement Torch CPU depuis l’index officiel PyTorch (même version que `requirements-prosody.txt`), avec cache pip BuildKit. Ne pas réinstaller le paquet PyPI CUDA dans l’image : W2V utilise le CPU, y compris sur Linux ARM64/Mac Docker.

## Whisper : tâches de fond pour le front Transcribe

`jobs.py` expose `POST /api/transcribe/jobs?lang=br|cy` (multipart `audio_file`,
réponse `202` avec `job_id`) et `GET /api/transcribe/jobs/{job_id}`. Le front
interroge l’état toutes les 3 s. Deux tâches sont acceptées par processus ;
le sémaphore Whisper reste partagé avec les anciennes routes synchrones et
sérialise les calculs. Une tâche peut donc attendre un ancien appel synchrone.

États : `processing`, `completed` avec `result`, `failed` avec `error`.
Les résultats sont enregistrés dans `data/transcription-jobs` (volume Docker
`backend_data`), personnalisable via `TRANSCRIPTION_JOBS_PATH`. Les fichiers
d’entrée sont supprimés à la fin de la tâche ; les résultats expirent après
24 h et sont nettoyés à l’accès ou lors d’une nouvelle soumission. Les tâches
en cours sont interrompues par un redémarrage ; les résultats terminés restent
lisibles. Cette implémentation suppose un seul processus backend. Les UUID
sont des secrets donnant accès aux résultats, sans authentification dédiée.

Le plafond initial des uploads partagés vient de la configuration, avec priorité
à `MAX_FILE_SIZE_MB`. `GET /api/upload-limits` ne révèle que les deux limites ;
`PUT /api/upload-limits` exige le compte administrateur existant et accepte un
entier positif `max_file_size_mb`, sans dépasser le plafond de déploiement.
Le réglage persiste dans `data/upload-limits.json`, chemin personnalisable via
`UPLOAD_LIMIT_SETTINGS_PATH`. Le défaut du compose local est 2048 Mio ; le
compose OVH reste à 200 Mio. Nginx constitue un plafond supplémentaire indépendant.

Tests ciblés :

```sh
backend/.venv/bin/python -m pytest backend/tests/test_transcription_jobs.py backend/tests/test_whisper_responsiveness.py backend/tests/test_upload_limits.py -q
```

[Configuration du front, limites locales et reprise](../../../apps/transcribe/README.md).
