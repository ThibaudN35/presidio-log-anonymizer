# Application web : relais entre le navigateur et les deux API Presidio.
# Trajet : navigateur -> POST /anonymize -> Analyzer -> Anonymizer -> navigateur.
# Analyzer détecte types/positions ; Anonymizer remplace les valeurs à ces positions.
# Les identifiants sont calculés dans Presidio, pas dans cette application.
# Références officielles :
# - Flask : https://flask.palletsprojects.com/en/stable/quickstart/
# - JavaScript/JSON : https://flask.palletsprojects.com/en/stable/patterns/javascript/
# - Requests : https://requests.readthedocs.io/en/latest/user/quickstart/
# - API Presidio, révision de référence du projet :
#   https://github.com/data-privacy-stack/presidio/blob/5028ae0e98ed582273ebaaf1d5bb1e00183924b6/docs/api-docs/api-docs.yml

import os

import requests
from flask import Flask, jsonify, render_template, request

# __name__ permet notamment à Flask de trouver templates/ et static/.
app = Flask(__name__)
# Compose fournit ces URL ; son DNS résout les noms analyzer et anonymizer.
# os.environ[...] exige la variable : son absence empêche le démarrage.
# L'orthographe ANALIZER_ADDR est conservée pour ce projet.
# rstrip enlève les / finaux avant l'ajout du chemin propre à chaque API.
analyzer_url = os.environ["ANALIZER_ADDR"].rstrip("/") + "/analyze"
anonymizer_url = os.environ["ANONYMIZER_ADDR"].rstrip("/") + "/anonymize"


# GET / rend la page HTML côté serveur, depuis templates/index.html.
@app.get("/")
def index():
    return render_template("index.html")


# POST /anonymize est appelé par le JavaScript sans recharger toute la page.
@app.post("/anonymize")
def anonymize():
    # Le navigateur envoie {"text": "..."}. Une clé absente donne une chaîne vide.
    # request désigne la requête entrante ; requests est le client HTTP sortant.
    text = request.get_json().get("text", "")
    # Une liste, un nombre ou null ne sont pas un texte : réponse HTTP 400.
    if not isinstance(text, str):
        return jsonify(error="Le texte doit être une chaîne de caractères."), 400
    # Un champ vide ne nécessite aucun appel aux services Presidio.
    if not text:
        return jsonify(text="")

    try:
        # Étape 1 : détecter dans le texte ORIGINAL, sans encore le remplacer.
        # La réponse contient types, positions start/end et scores de détection.
        # entities limite la requête aux IP et noms de serveurs, même si d'autres
        # détecteurs sont chargés dans Analyzer. Cela évite de remplacer INFO, etc.
        # HOSTNAME est notre type local, déclaré dans config/recognizers.yaml.
        # language=en correspond à la configuration et au modèle spaCy anglais.
        # json= sérialise le dictionnaire et ajoute le Content-Type approprié.
        # timeout=30 fixe les délais connexion/lecture ; ce n'est pas une limite
        # garantie de 30 secondes pour la durée totale de l'opération.
        # Référence : https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts
        analysis = requests.post(
            analyzer_url,
            json={
                "text": text,
                "language": "en",
                "entities": ["IP_ADDRESS", "HOSTNAME"],
            },
            timeout=30,
        )
        # Transforme les statuts HTTP 4xx/5xx en exception ; si l'analyse échoue,
        # on ne poursuit pas avec un appel Anonymizer.
        analysis.raise_for_status()
        # Étape 2 : envoyer le MÊME texte avec les positions retournées par Analyzer.
        # Modifier ce texte entre les appels rendrait les positions incorrectes.
        # DEFAULT est le choix utilisé quand aucun opérateur spécifique au type n'existe.
        # entity_counter est l'opérateur officiel enregistré par notre adaptateur.
        # Une nouvelle table vide est créée à CHAQUE requête : les répétitions
        # gardent leur identifiant dans ce texte, sans état partagé entre clics.
        result = requests.post(
            anonymizer_url,
            json={
                "text": text,
                "analyzer_results": analysis.json(),
                "anonymizers": {
                    "DEFAULT": {"type": "entity_counter", "entity_mapping": {}}
                },
            },
            timeout=30,
        )
        result.raise_for_status()
        # On renvoie seulement le texte final au navigateur, dans un objet JSON.
        return jsonify(text=result.json()["text"])
    # Connexion, timeout ou statut HTTP en échec : réponse HTTP 502 au navigateur.
    # Le détail de l'exception et le texte soumis ne sont pas affichés ici.
    except requests.RequestException:
        return jsonify(error="Impossible de terminer les appels à Presidio."), 502


# Exécuté par CMD ["python", "app.py"] dans le conteneur web.
# 0.0.0.0 écoute sur les interfaces DU CONTENEUR ; Compose publie le port sur
# 127.0.0.1:5001 de l'hôte. Le serveur intégré Flask convient à ce lab local.
# Référence : https://flask.palletsprojects.com/en/stable/server/
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
