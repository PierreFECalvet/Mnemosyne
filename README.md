# Mnemosyne NoteTool - Prise de Notes Vocales avec IA

Mnemosyne NoteTool est une application web de prise de notes vocales qui combine la transcription Speech-to-Text locale (via Whisper) avec l'assistance d'un LLM local (via LM Studio) pour la correction et l'amélioration du texte.

## Fonctionnalités

- **Transcription vocale en temps réel** : Utilisez votre microphone pour dicter vos notes
- **Correction automatique** : Demandez au LLM de corriger l'orthographe et la grammaire
- **Amélioration du style** : Reformulez et améliorez le style de vos notes
- **Interface de chat** : Interagissez avec l'assistant pour des clarifications
- **100% local** : Aucune donnée n'est envoyée sur Internet

## Prérequis

- Python 3.11 ou supérieur
- [LM Studio](https://lmstudio.ai/) installé et configuré (voir ci-dessous)
- Microphone fonctionnel
- macOS (testé sur Apple Silicon et Intel)

## Étape 1 : Installer et configurer LM Studio

1. **Télécharger LM Studio** depuis [lmstudio.ai](https://lmstudio.ai/)
   - Cliquez sur "Download for Mac"
   - Ouvrez le `.dmg` et glissez l'application dans Applications

2. **Lancer LM Studio** et télécharger un modèle de langage.
   Modèles recommandés pour la correction de texte en français :
   - **Qwen 2.5 7B Instruct** (bon compromis taille/qualité, ~4.5 GB)
   - **Mistral 7B Instruct v0.3** (excellent en français, ~4 GB)
   - **Llama 3.1 8B Instruct** (polyvalent, ~4.5 GB)
   - **Gemma 2 9B Instruct** (bonne qualité, ~5.5 GB)

   Pour télécharger un modèle :
   - Dans LM Studio, allez dans l'onglet **Discover** (icône loupe)
   - Recherchez par exemple `Qwen 2.5 7B Instruct`
   - Choisissez une variante quantifiée **Q4_K_M** (bon compromis qualité/taille)
   - Cliquez sur **Download**

3. **Charger le modèle et démarrer le serveur** :
   - Allez dans l'onglet **Developer** (icône `<>`)
   - Sélectionnez votre modèle dans le menu déroulant
   - Cliquez sur **Load Model**
   - Le serveur démarre automatiquement sur `http://localhost:1234`
   - Vérifiez que le statut affiche **Server running**

## Étape 2 : Installer NoteTool

1. **Créer un environnement virtuel Python** (recommandé) :
   ```bash
   cd /chemin/vers/Notetool
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

   > Sur Mac, si l'installation de `pywhispercpp` échoue, vous devrez peut-être
   > installer les outils de compilation :
   > ```bash
   > xcode-select --install
   > ```

3. **Le modèle Whisper** (pour la transcription vocale) sera téléchargé
   automatiquement au premier enregistrement (~1.5 GB pour le modèle `medium`).

## Étape 3 : Lancer l'application

1. **Vérifier que LM Studio tourne** avec un modèle chargé et le serveur actif

2. **Démarrer NoteTool** :
   ```bash
   python run.py
   ```

3. **Ouvrir le navigateur** à l'adresse : http://localhost:8000

4. **Utiliser l'interface** :
   - Cliquez sur **Enregistrer** pour commencer la dictée vocale
   - Le texte transcrit apparaît dans la zone de notes
   - Utilisez le chat à droite pour interagir avec l'assistant

## Commandes du Chat

| Commande | Description | 
|----------|-------------|
| `/review` | Révise le texte complet (orthographe, grammaire) |
| `/correct [mot]` | Corrige un mot spécifique dans son contexte |
| `/context [info]` | Ajoute du contexte (ex: `/context réunion sur le projet Alpha`) |
| `/style` | Améliore le style du texte |
| `/undo` | Annule la dernière modification |
| `/help` | Affiche l'aide |

Vous pouvez aussi taper une question en langage libre (sans commande `/`)
pour discuter avec l'assistant.

## Raccourcis Clavier

- **Espace** : Démarrer/arrêter l'enregistrement (quand le curseur n'est pas dans un champ texte)
- **Entrée** : Envoyer un message dans le chat
- **Ctrl+R** : Réviser le texte

## Configuration

Les paramètres peuvent être configurés via des variables d'environnement ou un fichier `.env` à la racine du projet :

```bash
# .env (optionnel)
NOTETOOL_LM_STUDIO_URL=http://localhost:1234
NOTETOOL_WHISPER_MODEL=medium
NOTETOOL_WHISPER_LANGUAGE=fr
NOTETOOL_PORT=8000
```

| Variable | Description | Défaut |
|----------|-------------|--------|
| `NOTETOOL_LM_STUDIO_URL` | URL du serveur LM Studio | `http://localhost:1234` |
| `NOTETOOL_WHISPER_MODEL` | Modèle Whisper (`small`, `medium`, `large-v3`) | `medium` |
| `NOTETOOL_WHISPER_LANGUAGE` | Langue de transcription | `fr` |
| `NOTETOOL_PORT` | Port du serveur NoteTool | `8000` |

## Structure du Projet

```
Notetool/
├── run.py                   # Lanceur principal
├── requirements.txt
├── pyproject.toml
├── src/notetool/
│   ├── __main__.py          # Support python -m notetool
│   ├── main.py              # Application FastAPI
│   ├── api/
│   │   ├── routes.py        # Routes HTTP
│   │   └── websocket.py     # Handlers WebSocket + commandes chat
│   ├── services/
│   │   ├── stt_service.py   # Transcription Whisper
│   │   ├── llm_service.py   # Client LM Studio
│   │   └── audio_processor.py
│   ├── models/
│   │   └── schemas.py       # Modèles Pydantic
│   └── config/
│       └── settings.py      # Configuration
├── static/
│   ├── index.html           # Interface web
│   ├── css/style.css
│   └── js/
│       ├── app.js           # Application principale
│       ├── audio.js         # Capture audio (WebRTC)
│       ├── websocket.js     # Communication WebSocket
│       └── ui.js            # Gestion de l'interface
└── tests/
```

## Dépannage

### "LLM: Non connecté" dans l'interface

1. Vérifiez que LM Studio est ouvert
2. Allez dans l'onglet **Developer** de LM Studio
3. Vérifiez qu'un modèle est chargé (bouton **Load Model**)
4. Vérifiez que le serveur affiche **Server running** sur le port 1234
5. Testez manuellement : `curl http://localhost:1234/v1/models`

### "Impossible d'accéder au microphone"

- Autorisez l'accès au microphone dans votre navigateur (Safari/Chrome/Firefox)
- Sur macOS, vérifiez **Préférences Système > Sécurité et confidentialité > Microphone**
- L'application doit être servie en HTTP sur localhost (pas de HTTPS nécessaire)

### Transcription lente

- Utilisez un modèle Whisper plus petit : `NOTETOOL_WHISPER_MODEL=small python run.py`
- Le modèle `medium` nécessite ~1.5 GB de RAM
- Sur Apple Silicon (M1/M2/M3/M4), la transcription est accélérée nativement

### Erreur d'installation de pywhispercpp

```bash
# Installer les outils de compilation Apple
xcode-select --install

# Si CMake manque
brew install cmake

# Réessayer l'installation
pip install pywhispercpp
```

## Licence

MIT
