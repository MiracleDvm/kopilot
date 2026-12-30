# Copilote Suivi-Évaluation (M&E)

Prototype local pour transformer des notes de visite en données structurées, adaptées aux équipes terrain. Le projet est conçu pour démarrer sans clé API et sans envoyer les données des bénéficiaires à un modèle externe.

## Fonctionnalités

- Extraction en français du nom indiqué après « chez », de la commune, de l'activité, de l'effectif, des pertes et du besoin de financement.
- Calcul du taux de mortalité et alerte configurable (seuil par défaut : 5 %).
- Export append-only en CSV, lisible par Excel et Power BI ; synchronisation directe facultative avec Google Sheets.
- Bot Telegram facultatif pour saisir du texte ; transcription vocale française facultative avec Whisper local (`faster-whisper`).
- Outil de masquage des numéros de téléphone et des noms précédés d'un titre, à appliquer avant tout envoi externe.

> **Limites du prototype :** l'extraction est fondée sur des règles et doit être vérifiée par un conseiller. Elle n'est ni un modèle génératif ni une validation réglementaire. Les motifs d'anonymisation ne détectent pas tous les identifiants. Le CSV contient le texte brut : protégez le poste et le fichier, limitez les accès et définissez une durée de conservation avant usage réel. Vérifiez la conformité avec l'APDP et les règles de TechnoServe avant tout déploiement.

## Installation

Python 3.10 ou plus récent :

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

## Utilisation en ligne de commande

```powershell
mes-copilot "Visite chez Mme Koffi à Abomey-Calavi, élevage de 500 poulets de chair, perte de 10 sujets cette semaine, besoin d'un crédit de 300 000 FCFA pour l'aliment"
```

La commande affiche le résultat JSON et l'ajoute par défaut à `data/visits.csv`. Le seuil peut être changé, par exemple `--threshold 0.02`, et le chemin CSV avec `--csv visites.csv`.

## Synchronisation Google Sheets (facultative)

1. Installez `python -m pip install -e ".[sheets]"` (ou `python -m pip install -e ".[sheets,test]"` pour les tests).
2. Dans Google Cloud, activez l'API Google Sheets et créez un compte de service. Conservez son fichier JSON de clés **hors du dépôt**.
3. Créez un tableur avec un onglet nommé `Visites`, puis partagez-le en accès éditeur avec l'adresse e-mail du compte de service. L'intégration crée la ligne d'en-tête si l'onglet est vide et vérifie l'en-tête avant chaque ajout.
4. Configurez les variables d'environnement dans le terminal qui lancera le programme :

```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\chemin\securise\service-account.json"
$env:MES_GOOGLE_SPREADSHEET_ID = "identifiant-du-tableur-dans-son-URL"
# Facultatif, valeur par défaut : Visites
$env:MES_GOOGLE_SHEET_NAME = "Visites"
```

Le CLI et le bot continuent d'enregistrer localement dans le CSV ; si Google Sheets est configuré, ils y ajoutent aussi chaque visite. En cas d'échec de synchronisation, le CSV reste enregistré et une erreur est signalée. Le tableur reçoit les champs structurés **ainsi que la note originale**, qui peut contenir des données personnelles. Vérifiez les règles de partage, la minimisation des données et la conformité APDP/organisationnelle avant d'activer cette option. N'ajoutez jamais le fichier de clés au dépôt.

## Bot Telegram (facultatif)

1. Installez `python -m pip install -e ".[bot]"`.
2. Créez un bot avec BotFather et définissez `TELEGRAM_BOT_TOKEN`.
3. Renseignez `MES_ALLOWED_CHAT_IDS` avec les identifiants Telegram autorisés, séparés par des virgules.
4. Lancez `python -m mes_copilot.telegram_bot`.

Pour les notes vocales, installez aussi `python -m pip install -e ".[audio]"`. Le modèle Whisper `tiny` est téléchargé localement à son premier lancement ; choisissez un autre modèle via `WHISPER_MODEL` selon les ressources disponibles. Le bot télécharge l'audio Telegram et le transcrit sur la machine qui l'exécute. Le déploiement du bot implique donc un transfert vers Telegram : n'y envoyez pas de données sensibles sans validation organisationnelle.

Variables facultatives :

- `MES_CSV_PATH` : chemin de sortie, par défaut `data/visits.csv`.
- `MES_MORTALITY_THRESHOLD` : fraction d'alerte, par défaut `0.05`.
- `WHISPER_MODEL` : modèle faster-whisper, par défaut `tiny`.
- `MES_ALLOWED_CHAT_IDS` : liste obligatoire des identifiants Telegram autorisés pour le bot.
- `GOOGLE_APPLICATION_CREDENTIALS` et `MES_GOOGLE_SPREADSHEET_ID` : activent ensemble la synchronisation Google Sheets ; `MES_GOOGLE_SHEET_NAME` choisit l'onglet.

## Anonymisation avant un traitement externe

```python
from mes_copilot.privacy import anonymize_text

masked = anonymize_text("Visite chez Mme Koffi, téléphone +229 97 12 34 56")
print(masked.text)  # Identifiants remplacés par des jetons
# N'envoyez que masked.text. Gardez les remplacements en mémoire si une
# restitution locale est nécessaire ; ne les journalisez pas.
```

Le composant d'anonymisation n'est pas branché à un LLM, car aucun appel LLM n'est requis dans cette version.

## Tests

```powershell
python -m pytest
```

## Structure des données

`client_name`, `commune`, `activity`, `livestock_count`, `mortality_count`, `financing_need_fcfa`, `mortality_rate`, `alert`, `original_text`.

Un connecteur Airtable, une revue humaine intégrée et une intégration de tableau de bord nécessitent une configuration et des règles d'accès propres au déploiement ; ils ne sont pas inclus dans ce MVP.
