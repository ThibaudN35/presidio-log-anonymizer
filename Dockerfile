# Image de l'application web uniquement ; Presidio utilise ses images officielles.
# Référence : https://docs.docker.com/reference/dockerfile/
# Après modification de app.py, templates/ ou static/, reconstruire cette image.
# Python et Alpine sont fournis par l'image ; aucun venv de l'hôte n'est copié.
FROM python:3.14-alpine

# Le venv est créé DANS l'image. Le PATH suffit pour utiliser son python/pip,
# sans source ni script activate au démarrage.
# PYTHONUNBUFFERED : sorties Python immédiates dans les logs du conteneur.
# PYTHONDONTWRITEBYTECODE : évite les fichiers .pyc. FLASK_DEBUG : debug désactivé.
ENV VIRTUAL_ENV=/opt/venv
ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FLASK_DEBUG=0

# Les instructions suivantes et la commande de démarrage utilisent /app.
WORKDIR /app
RUN python -m venv "$VIRTUAL_ENV" && adduser -D -u 10001 web
# Installer les dépendances avant de copier le code permet de réutiliser cette
# couche du cache tant que requirements.txt ne change pas.
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

# Sources copiées au build : les fichiers web ne sont pas montés au runtime.
COPY app.py ./
COPY templates/ ./templates/
COPY static/ ./static/
# Le processus web tourne sous l'utilisateur créé plus haut, sans privilège root.
USER 10001:10001

# Démarrage automatique du lab : Flask écoute sur le port 5000 dans le conteneur.
CMD ["python", "app.py"]
