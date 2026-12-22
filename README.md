# Prières de Maroua vers Google Calendar

Ce programme récupère les horaires AlAdhan de Fajr, Dhuhr, Asr, Maghrib et Isha pour Maroua (10.5910, 14.3159). Il synchronise aujourd’hui et les six jours suivants selon `Africa/Douala`, avec la méthode MWL (3) et l’école standard pour Asr (0). Les horaires sont recalculés chaque jour par AlAdhan pour tenir compte des variations saisonnières. Ils peuvent différer des horaires retenus par une mosquée locale.

## Installation locale

Python 3.12 est utilisé dans GitHub Actions. Depuis la racine du projet, créez un environnement virtuel puis installez les dépendances.

```sh
python -m venv .venv
```

Activez l’environnement avec `.venv\Scripts\Activate.ps1` sous PowerShell ou `source .venv/bin/activate` sous Linux/macOS, puis lancez les commandes suivantes.

```sh
python -m pip install -r requirements.txt
python -m prayer_sync --dry-run
python -m unittest discover -s tests -v
```

La simulation appelle AlAdhan et affiche les 35 événements sans accès à Google. `--start-date 2027-01-01` permet de choisir une autre date de départ pour une exécution ponctuelle.

## Configuration Google Cloud et Calendar

1. Dans [Google Cloud Console](https://console.cloud.google.com/), créez ou sélectionnez un projet et activez **Google Calendar API** dans les API et services.
2. Dans **IAM et administration > Comptes de service**, créez un compte de service. Dans ses clés, créez une clé JSON si votre organisation l’autorise. Conservez ce fichier dans un emplacement privé.
3. Dans Google Calendar, créez un calendrier secondaire dédié aux prières. Dans ses paramètres de partage, ajoutez l’adresse du compte de service (`client_email` du JSON) avec l’autorisation **Modifier les événements**. Si le partage est bloqué, vérifiez les règles de votre organisation avec son administrateur.
4. Dans les paramètres du calendrier, copiez son **ID du calendrier**. Utilisez cet ID comme `GOOGLE_CALENDAR_ID`.

Pour une exécution locale, définissez `GOOGLE_SERVICE_ACCOUNT_JSON` avec le contenu complet du fichier JSON et `GOOGLE_CALENDAR_ID` avec l’ID du calendrier. Ne publiez jamais la clé et ne la placez pas dans le dépôt. Lancez ensuite `python -m prayer_sync`. Le programme n’utilise pas de délégation à l’échelle du domaine.

## GitHub Actions

Dans **Settings > Secrets and variables > Actions** du dépôt, ajoutez le secret `GOOGLE_SERVICE_ACCOUNT_JSON` contenant le JSON complet et la variable `GOOGLE_CALENDAR_ID` contenant l’ID du calendrier. Les variables suivantes sont facultatives.

| Variable | Valeur par défaut | Effet |
| --- | --- | --- |
| `PRAYER_DURATION_MINUTES` | `15` | Durée positive de chaque événement en minutes |
| `PRAYER_OFFSETS_JSON` | `{}` | Décalages entiers en minutes, par exemple `{"Fajr": -5, "Isha": 3}` |

Les mêmes variables d’environnement fonctionnent localement. Les noms acceptés sont `Fajr`, `Dhuhr`, `Asr`, `Maghrib` et `Isha`. Une valeur négative avance l’événement. Les décalages sont appliqués après le calcul AlAdhan.

Le workflow `.github/workflows/prayer-sync.yml` s’exécute chaque dimanche à 23 h 15 UTC, soit le lundi à 00 h 15 à Maroua. Il doit se trouver sur la branche par défaut. GitHub peut retarder un lancement planifié. Pour lancer immédiatement, ouvrez **Actions > Synchroniser les prières > Run workflow**. Lancez-le une première fois après la configuration pour remplir le calendrier.

## Synchronisation et dépannage

Chaque événement possède un identifiant SHA-256 déterminé par le lieu, la date de prière et son nom. Une nouvelle exécution met à jour les événements existants, notamment après un changement de décalage ou de durée. Une propriété privée identifie les événements gérés par le script. Les autres événements et les dates hors de la fenêtre ne sont pas supprimés. Une erreur après le début des écritures peut laisser une synchronisation partielle. Relancez le workflow pour la terminer.

Une erreur d’accès Google invite à vérifier l’activation de l’API, l’ID et le partage avec le compte de service. Si un événement géré a été supprimé manuellement, Google peut conserver son identifiant. Restaurez-le depuis la corbeille avant de relancer. Vérifiez les journaux Actions en cas d’échec AlAdhan ou de configuration invalide. Le script valide les sept réponses avant toute écriture Google.

## Références

- [API AlAdhan](https://aladhan.com/prayer-times-api)
- [Google Calendar API, événements](https://developers.google.com/workspace/calendar/api/v3/reference/events)
- [Propriétés étendues Google Calendar](https://developers.google.com/workspace/calendar/api/guides/extended-properties)
- [Planification GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onschedule)
