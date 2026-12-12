# Adaptateur LOCAL exécuté dans le conteneur Presidio Anonymizer.
# Il conserve le serveur REST amont et y enregistre le compteur officiel.
# La classe du compteur reste copiée sans modification : voir UPSTREAM.md
# pour la provenance complète, le SHA-256 et la licence dans LICENSE.presidio.
# Révision amont de référence : 5028ae0e98ed582273ebaaf1d5bb1e00183924b6.
# Source exacte du compteur (les fautes de frappe du chemin viennent de l'amont) :
# https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/docs/samples/deployments/openai-anonymaztion-and-deanonymaztion-best-practices/src/api/services/anonymizers/instance_counter_anonymizer.py
# Exemple officiel : https://presidio.dataprivacystack.org/samples/python/pseudonymization/
# Source du moteur pour les chevauchements et les options utilisées :
# https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/presidio-anonymizer/presidio_anonymizer/anonymizer_engine.py
# Vérifié avec le SDK 2.2.366 ; les tags latest des images restent mobiles.

# Ici app est le serveur REST DANS L'IMAGE Anonymizer, pas notre app.py web :
# les deux fichiers sont dans des conteneurs distincts.
# Source du serveur réutilisé :
# https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/presidio-anonymizer/app.py
from app import Server
from instance_counter_anonymizer import InstanceCounterAnonymizer
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


# L'héritage permet de compléter le moteur en réutilisant ses fonctions natives.
class NumberedAnonymizerEngine(AnonymizerEngine):
    def __init__(self):
        # Initialise le moteur parent et ses opérateurs natifs.
        # L'enregistrement suivant rend le compteur disponible, sans le sélectionner :
        # le client choisit l'opérateur dans le corps JSON de la requête.
        super().__init__()
        self.add_anonymizer(InstanceCounterAnonymizer)

    # **kwargs transmet au moteur natif les options additionnelles de l'appelant.
    def anonymize(self, text, analyzer_results, operators=None, **kwargs):
        # N'ajoute cette préparation que si la requête sélectionne le compteur.
        # Sans ce choix, l'appel final conserve le comportement natif de Presidio.
        if any(op.operator_name == "entity_counter" for op in (operators or {}).values()):
            # Garder les occurrences voisines distinctes pour le compteur.
            # Sinon deux noms séparés par un espace peuvent devenir une seule entité.
            # setdefault conserve une valeur explicitement fournie par un autre appelant.
            kwargs.setdefault("merge_entities_with_spaces", False)
            # Résoudre les chevauchements sans modifier le texte.
            # Passe 1 : keep laisse les valeurs intactes, mais le moteur résout les
            # chevauchements. Les positions restent celles du texte original.
            # Une détection écartée ne consomme donc aucun numéro.
            # Le moteur copie analyzer_results : cette passe ne modifie pas la liste
            # d'origine, réutilisée lors de la passe finale.
            kept = super().anonymize(
                text, analyzer_results,
                operators={"DEFAULT": OperatorConfig("keep")}, **kwargs
            )
            # La classe officielle prépare les correspondances valeur -> alias.
            # C'est elle qui choisit le format <TYPE_0> et retrouve les valeurs connues.
            counter = InstanceCounterAnonymizer()
            # Tri par position croissante : première apparition de gauche à droite,
            # en continu dans tout le texte, y compris les lignes suivantes.
            for entity in sorted(kept.items, key=lambda item: item.start):
                # Un choix spécifique au type est prioritaire sur DEFAULT.
                # Une requête peut mélanger entity_counter et d'autres opérateurs.
                operator = operators.get(entity.entity_type, operators.get("DEFAULT"))
                if operator and operator.operator_name == "entity_counter":
                    # Copie superficielle : le dictionnaire de paramètres est recréé,
                    # mais la table imbriquée entity_mapping reste partagée avec la passe
                    # finale AU SEIN DE CETTE REQUÊTE, pour conserver les numéros attribués.
                    params = {**operator.params, "entity_type": entity.entity_type}
                    # Validation ET attribution sont déléguées au module officiel :
                    # l'adaptateur ne recode ni le compteur ni le format des alias.
                    counter.validate(params)
                    counter.operate(entity.text, params)
        # Passe finale : le moteur remplace de droite à gauche pour garder les
        # positions valides ; il retrouve les numéros déjà dans entity_mapping.
        # Compteurs distincts par type ; IPv4/IPv6 partagent IP_ADDRESS.
        # Comparaison des valeurs exactes : aucune normalisation de casse ou
        # d'écriture IPv6 n'est ajoutée par cet adaptateur.
        return super().anonymize(
            text, analyzer_results, operators=operators, **kwargs
        )


# Point d'entrée appelé par Gunicorn, configuré dans compose.yaml.
def create_app():
    # Garde les routes, conversions JSON et réponses du serveur REST officiel ;
    # seul son moteur Anonymizer est remplacé par notre sous-classe.
    # L'intégration app.Server est à revérifier lors d'un changement d'image.
    server = Server()
    server.anonymizer = NumberedAnonymizerEngine()
    return server.app
