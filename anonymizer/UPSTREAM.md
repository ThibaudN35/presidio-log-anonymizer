# Provenance de l'opérateur

`instance_counter_anonymizer.py` est une copie **inchangée, octet pour octet** du
fichier fourni dans l'exemple officiel Invisio du projet Presidio.

- Projet : Presidio, Data Privacy Stack.
- Dépôt : https://github.com/data-privacy-stack/presidio
- Révision figée : `5028ae0e98ed582273ebaaf1d5bb1e00183924b6`.
- Chemin amont : `docs/samples/deployments/openai-anonymaztion-and-deanonymaztion-best-practices/src/api/services/anonymizers/instance_counter_anonymizer.py`.
- Source : https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/docs/samples/deployments/openai-anonymaztion-and-deanonymaztion-best-practices/src/api/services/anonymizers/instance_counter_anonymizer.py
- Téléchargement : https://raw.githubusercontent.com/data-privacy-stack/presidio/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/docs/samples/deployments/openai-anonymaztion-and-deanonymaztion-best-practices/src/api/services/anonymizers/instance_counter_anonymizer.py
- SHA-256 du fichier : `1f74922d85633774e2e8f017395ae93937bacbf66d151b5294d1a44f10f196a9`.
- Licence amont : MIT, copiée intégralement dans `LICENSE.presidio` depuis la même révision.
- Source licence : https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/LICENSE
- SHA-256 de la licence : `f3e86ee59a49bcfb0d9a9547484d55224ea7b2d04f95b1947b4d18d17f6de535`.
- Récupéré le : 2026-12-12T20:24:48.280761+00:00.
- Modifications locales du fichier amont : aucune.

`numbered_service.py` est notre adaptateur local : il charge cet opérateur dans
le serveur Anonymizer officiel. Le choix de l'opérateur et la table initiale
`entity_mapping: {}` sont transmis par Flask dans le corps JSON de la requête.
L'adaptateur désactive la fusion des entités voisines lorsque le compteur est
sélectionné, afin de préserver les occurrences distinctes. Il ne choisit pas
l'opérateur à la place du client. Ce fichier ne fait pas partie du code amont.

Le compteur officiel produit `<TYPE_0>`, `<TYPE_1>`, etc. Utilisé seul, il attribue
les numéros selon l'ordre de remplacement du moteur, généralement de droite à
gauche. Notre adaptateur prépare la table dans l'ordre de lecture : il réutilise
l'opérateur natif `keep` pour obtenir les entités retenues après résolution des
chevauchements, puis appelle le compteur officiel de gauche à droite avant les
remplacements. Cette adaptation ne modifie pas le fichier du compteur amont.
Une même valeur exacte, pour un même type, reprend son identifiant au sein de
la requête. Le module ne normalise pas les IPv6 ni la casse des noms.

Le fichier est fourni comme exemple dans le dépôt, pas comme opérateur installé
par défaut par `presidio-anonymizer`. La copie est figée pour éviter de changer
son comportement à chaque déploiement. Une mise à jour amont reste volontaire :
remplacer le module et la licence depuis une révision vérifiée, actualiser ce
document et leurs empreintes, puis refaire les vérifications d'intégration.
