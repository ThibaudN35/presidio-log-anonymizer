# Flask + Presidio

Application locale pour coller des logs et remplacer les IPv4, IPv6 et noms DNS
par des alias numérotés. Une même valeur exacte conserve son alias dans le texte ;
les correspondances sont recréées à chaque requête.

Trois services : une application Flask construite depuis ce dossier, puis Analyzer
et Anonymizer utilisant les images officielles Presidio. Aucun build local de
Presidio. Le code et les configurations sont commentés en français pour des
profils infra, avec des liens vers les documentations et sources officielles.

## Construire et démarrer

Depuis `/Users/thibaud/workspace/atelier/flask` :

```sh
cd /Users/thibaud/workspace/atelier/flask
docker compose pull analyzer anonymizer
docker compose build app
docker compose up -d --no-build --pull never --wait
```

Le téléchargement et le build nécessitent les accès aux registres et dépôts de
paquets. La dernière commande utilise les images déjà présentes et attend les
conditions de santé configurées. Les services Presidio ne sont pas reconstruits.

Puis ouvre **http://127.0.0.1:5001/**. L'application démarre automatiquement :
aucune installation manuelle, activation de venv ou commande Python n'est
nécessaire dans le conteneur. Le port 5001 du Mac évite le conflit AirPlay constaté
sur 5000. Flask continue d'écouter sur le port 5000 dans son conteneur.

Les essais manuels rapportés par l'utilisateur dans l'interface ont confirmé la
numérotation dans l'ordre de lecture, la conservation des identifiants répétés et
le maintien de `INFO`/`WARN`. Ces résultats sont distincts des vérifications locales
hors Docker décrites plus bas. La mise à jour de ce README ne nécessite aucun build
ni redémarrage.

## Structure

```text
.
├── compose.yaml
├── Dockerfile
├── requirements.txt
├── .dockerignore
├── app.py
├── anonymizer/
│   ├── numbered_service.py
│   ├── instance_counter_anonymizer.py
│   ├── UPSTREAM.md
│   └── LICENSE.presidio
├── templates/index.html
├── static/css/bootstrap.min.css
└── config/
    ├── analyzer.yaml
    ├── nlp.yaml
    └── recognizers.yaml
```

Les cinq dossiers historiques `.backup-*`, dont l'ancienne application et son
venv, ont été supprimés définitivement. Aucun retour arrière à partir de ces
sauvegardes n'est disponible dans le dossier du projet.

`.dockerignore` limite le contexte de build aux fichiers nécessaires à l'image
web. Les configurations et modules Anonymizer sont fournis par des montages.

## Fonctionnement

La zone de droite reste vide jusqu'au clic sur **Anonymiser**. Au clic :

1. Le navigateur envoie le texte de gauche à Flask, sur `/anonymize`.
2. Flask appelle Analyzer sur `/analyze`, avec le texte, `language: en` et le
   filtre `entities: ["IP_ADDRESS", "HOSTNAME"]`.
3. Flask appelle Anonymizer sur `/anonymize`, avec le même texte et les détections.
4. Le navigateur affiche le champ `text` de la réponse dans la zone de droite.

Les variables suivantes sont définies pour Flask dans Compose :

```yaml
ANALIZER_ADDR: http://analyzer:3000
ANONYMIZER_ADDR: http://anonymizer:3000
```

Leur valeur est une URL de base sans endpoint. L'orthographe `ANALIZER_ADDR`
est conservée dans le code et Compose. Chaque appel utilise `timeout=30` : il
s'agit de délais de connexion/lecture, pas d'une durée totale maximale garantie
pour l'opération. Voir la [documentation Requests sur les timeouts](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts).
Les erreurs de requête à Presidio renvoient un message générique à l'interface.

La numérotation est réalisée dans le service **Presidio Anonymizer**, avec
`InstanceCounterAnonymizer` fourni par l'exemple officiel Invisio. Flask transmet
le texte et les résultats d'analyse sans calculer d'identifiants.

Le fichier amont est repris **sans modification**, au commit `5028ae0e98ed582273ebaaf1d5bb1e00183924b6`.
Sa source, sa licence MIT complète et son SHA-256 sont conservés dans
[`anonymizer/UPSTREAM.md`](anonymizer/UPSTREAM.md) et
[`anonymizer/LICENSE.presidio`](anonymizer/LICENSE.presidio).

Son format natif est `<HOSTNAME_0>`, `<HOSTNAME_1>`, `<IP_ADDRESS_0>`, etc.
Les compteurs commencent à zéro, selon la première apparition des entités
retenues dans le texte, de gauche à droite. Une même valeur exacte, pour un même
type, conserve son identifiant au sein du texte. Les compteurs et correspondances
sont recréés à chaque requête ; la table de correspondance n'est pas conservée
entre deux clics. Chaque type possède son compteur : IPv4 et IPv6 partagent
`IP_ADDRESS`, tandis que les noms DNS utilisent `HOSTNAME`. Le moteur n'associe pas
un nom de serveur à son adresse IP. Les variantes d'écriture d'une IPv6 et les
différences de casse restent distinctes.

`anonymizer/numbered_service.py` est notre petit adaptateur : il enregistre
l'opérateur dans Presidio. Quand ce compteur est sélectionné, il désactive la
fusion des entités séparées par des espaces pour préserver les occurrences
distinctes. Le fichier du compteur reste strictement inchangé.

Pour obtenir l'ordre de lecture, l'adaptateur effectue une première passe native
`keep` : le texte reste inchangé et Presidio résout les chevauchements. Il appelle
ensuite le compteur officiel sur les entités retenues, triées de gauche à droite,
pour préparer la correspondance. La passe de remplacement native retrouve ces
identifiants déjà attribués, même si elle travaille de droite à gauche. Cela ajoute
une passe interne, sans appel HTTP ni dépendance supplémentaires. Les compteurs
restent gérés par le module officiel, sans reproduire sa logique dans l'adaptateur.

Le choix est transmis dans le **corps JSON de POST /anonymize**, par l'application
Flask. Ce choix configure le moteur ; Flask ne calcule aucun identifiant :

```json
{
  "anonymizers": {
    "DEFAULT": {
      "type": "entity_counter",
      "entity_mapping": {}
    }
  }
}
```

Cet extrait représente le paramètre de sélection ; la requête complète contient
aussi `text` et `analyzer_results`.

Une nouvelle table vide est envoyée à chaque requête. L'adaptateur la fait remplir
par le compteur officiel, de gauche à droite, avant les remplacements. Si un autre client ne transmet pas d'opérateur,
le comportement standard de Presidio (`replace`) reste disponible ; le service
ne force pas le compteur par défaut. Les autres opérateurs natifs peuvent être
sélectionnés par le même paramètre.

L'image officielle `presidio-anonymizer:latest` est conservée. Le dossier
`anonymizer/` est monté en lecture seule et la commande Gunicorn charge notre
point d'entrée, qui réutilise le serveur REST officiel. Aucun build Presidio
n'est nécessaire. L'adaptateur dépend du module serveur `app.Server` présent
dans l'image officielle ; cette intégration doit être revérifiée lors des mises
à jour du tag `latest`.

Les opérations à effectuer après une modification sont regroupées dans la section
[Appliquer une modification](#appliquer-une-modification).

## Images et dépendances

Le Compose référence les tags officiels suivants :

- `ghcr.io/data-privacy-stack/presidio-analyzer:latest`
- `ghcr.io/data-privacy-stack/presidio-anonymizer:latest`

La documentation officielle indique que GHCR remplace les anciennes images MCR.
Les tags `latest` sont mobiles : `docker compose pull analyzer anonymizer`
récupère leur version courante. Il n'y a pas de digest ou de version Presidio figée
ici, conformément à la demande ; un futur `pull` peut changer leur comportement.

Seule l'application web possède un Dockerfile local. Elle utilise Python 3.14
Alpine, un venv créé dans l'image et deux dépendances directes : Flask 3.1.3 et
requests 2.34.2, fixées dans `requirements.txt`. Les dépendances transitives ne sont
pas verrouillées séparément. Aucun venv de l'hôte n'est requis : celui de
l'application est créé dans l'image, sous `/opt/venv`.
Le conteneur démarre sous un utilisateur non root, avec le debug Flask désactivé.
Le serveur intégré Flask convient à ce lab local ; ce n'est pas un déploiement
préparé pour une exposition en production.

Bootstrap 5.3.9 est fourni localement dans `static/css/`. La page n'utilise pas de CDN.

## Configuration YAML

`config/` est monté en lecture seule dans Analyzer. Ses trois fichiers sont
chargés via `ANALYZER_CONF_FILE`, `NLP_CONF_FILE` et
`RECOGNIZER_REGISTRY_CONF_FILE`, sans modifier le Python de Presidio.

- `nlp.yaml` sélectionne spaCy et le modèle anglais `en_core_web_lg`. Ce modèle
  doit être disponible dans l'image Analyzer utilisée ; le tag `latest` ne fige
  pas son contenu. Le YAML ne contient pas les fichiers du modèle.
- `analyzer.yaml` configure la langue et le seuil de détection.
- `recognizers.yaml` charge les détecteurs IP, e-mail, spaCy et une règle FQDN.

La règle FQDN est générique : elle peut également détecter des noms de fichiers.
Adapte-la à tes suffixes pour réduire les faux positifs. Les noms courts exigent
une règle dédiée.

Le registre contient aussi les détecteurs e-mail et spaCy. Leur présence ne
signifie pas que leurs types sont demandés : la requête actuelle de `app.py` se
limite à **`IP_ADDRESS` et `HOSTNAME`**. Les autres types (personnes, dates,
organisations, e-mails, etc.) ne sont pas anonymisés par cette interface.
Le filtre explique pourquoi `INFO` et `WARN` restent normalement inchangés.

## Appliquer une modification

Toutes les commandes suivantes se lancent depuis le dossier du projet.

| Fichiers modifiés | Mode de chargement | Action pour charger la modification |
|---|---|---|
| `app.py`, `templates/`, `static/`, `requirements.txt`, `Dockerfile` | Copiés ou utilisés au build de l'image web | Reconstruire et recréer `app` |
| `config/*.yaml` | Montés en lecture seule dans Analyzer | Redémarrer `analyzer` |
| `anonymizer/*.py` | Montés en lecture seule dans Anonymizer | Redémarrer `anonymizer` |
| `compose.yaml` : variables, montages, ports ou commande | Configuration appliquée à la création des conteneurs | Relancer `up` pour recréer les services concernés |

Pour le code ou les dépendances de l'application web :

```sh
docker compose up -d --build --no-deps app
```

`--no-deps` évite de relancer les services Presidio avec cette commande. La
recréation de l'application entraîne une courte interruption de l'interface.

Pour les fichiers montés :

```sh
# Après modification des YAML :
docker compose restart analyzer

# Après modification de l'adaptateur ou du compteur :
docker compose restart anonymizer
```

Pour une modification de la configuration Compose, avec les images déjà présentes :

```sh
docker compose up -d --no-build --pull never --wait
```

Un simple `restart` n'applique pas les changements de variables d'environnement,
de montages ou de commande dans Compose. Voir les documentations officielles de
[`up`](https://docs.docker.com/reference/cli/docker/compose/up/) et
[`restart`](https://docs.docker.com/reference/cli/docker/compose/restart/).

Une modification limitée aux commentaires ne change pas le comportement : aucune
relance n'est nécessaire pour le fonctionnement. Reconstruire `app` reste utile si
l'on souhaite aussi retrouver les commentaires à jour dans ses fichiers embarqués.
Modifier ce README ne nécessite aucune opération Docker.

## Réseau et arrêt

Seul Flask est publié sur le Mac, sur `127.0.0.1:5001`. Les API Presidio sont
accessibles à Flask sur le réseau interne `presidio`, sans port publié.
Flask rejoint également le réseau bridge standard : ce Compose ne garantit pas
un air gap complet. Les modèles et dépendances doivent être présents avant
un usage hors ligne ; un modèle absent ne pourra pas être téléchargé par Analyzer
sur son réseau interne. Aucun service d'IA externe n'est configuré.

Pour arrêter les ressources de ce projet, en conservant les fichiers et images :

```sh
docker compose down
```

Le projet Compose s'appelle `flask-presidio` ; les commandes ci-dessus ciblent ce
projet lorsqu'elles sont exécutées depuis ce dossier.

## Vérifications réalisées

Les vérifications locales ci-dessous ont été effectuées pendant la préparation,
sans build ni démarrage Docker. Ce sont des contrôles ponctuels ; aucun script de
test n'est livré dans le dossier du projet. Les essais du moteur ont utilisé le
SDK Presidio **2.2.366**, ce qui ne fige pas la version des images `latest` :

- `docker compose config --quiet` : configuration valide.
- Syntaxe Python et JavaScript, rendu HTML et distribution du CSS local : OK.
- Deux appels dans le bon ordre, avec le texte original et les détections : OK,
  avec des réponses Presidio simulées.
- Entrée vide, type invalide, timeout et arrêt après échec Analyzer : OK.
- JavaScript exécuté avec un DOM simulé : aucun appel avant le clic, bouton
  désactivé pendant l'attente, affichage du retour et réactivation du bouton : OK.
- Opérateur amont inchangé, enregistré dans le serveur REST officiel exécuté
  en mémoire via le client de test Flask : numérotation de gauche à droite,
  répétitions, IPv4, IPv6, Unicode, sauts de ligne et choix d'opérateur : OK.
- Chevauchements résolus par le moteur sans consommer d'identifiant pour une
  détection écartée, compteurs par type et opérateurs mélangés : OK.
- Vingt requêtes concurrentes : correspondances indépendantes et compteurs
  réinitialisés à chaque requête : OK. Ces essais n'utilisent pas Gunicorn ou Docker.
- Choix `entity_counter` transmis par Flask dans le JSON, avec Analyzer simulé
  et API Anonymizer officielle exécutée via son client Flask : OK. Sans choix
  explicite, le comportement natif `replace` reste disponible : OK.
- Empreintes SHA-256 du compteur officiel et de sa licence conservées : OK.
- Ajout des commentaires : structure Python, données YAML et instructions Docker
  inchangées ; rendu Jinja et syntaxe JavaScript valides.
- Suppression des cinq sauvegardes : les 15 fichiers conservés sont restés
  identiques, vérification des empreintes SHA-256 effectuée.

L'utilisateur a ensuite rapporté un résultat correct depuis l'interface : seuls
les IP et noms DNS sont remplacés, dans l'ordre de lecture, avec réutilisation des
identifiants. Cela constitue une validation manuelle de l'exemple fourni ; ce n'est
pas une mesure de couverture sur tous les formats de logs.

Les essais locaux ne valident pas le contenu d'une future image `latest` ni son
démarrage Docker. L'assistant n'a exécuté aucun build, pull ou démarrage Docker.

## Références officielles

- [Installation Presidio et images GHCR](https://github.com/data-privacy-stack/presidio/blob/main/docs/installation.md)
- [Image Analyzer](https://github.com/data-privacy-stack/presidio/pkgs/container/presidio-analyzer)
- [Image Anonymizer](https://github.com/data-privacy-stack/presidio/pkgs/container/presidio-anonymizer)
- [API Presidio, révision de référence](https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/docs/api-docs/api-docs.yml)
- [Exemple officiel de pseudonymisation](https://presidio.dataprivacystack.org/samples/python/pseudonymization/)
- [Provenance du compteur copié](anonymizer/UPSTREAM.md)
- [Configuration Analyzer par fichiers](https://presidio.dataprivacystack.org/analyzer/analyzer_engine_provider/)
- [Flask : appels JavaScript et JSON](https://flask.palletsprojects.com/en/stable/patterns/javascript/)
- [Flask : serveur intégré](https://flask.palletsprojects.com/en/stable/server/)
- [Réseaux Compose](https://docs.docker.com/compose/how-tos/networking/)
