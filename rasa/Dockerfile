# Serveur Rasa (NLU + dialogues). Le modèle est entraîné pendant la construction de
# l'image : un clone neuf du dépôt n'a pas de dossier models/ (ignoré par Git).
FROM rasa/rasa:3.6.20

WORKDIR /app

# Composant personnalisé components.unknown_words.UnknownWordsFallback importable.
ENV PYTHONPATH=/app

COPY --chown=1001:0 config.yml domain.yml credentials.yml endpoints.yml endpoints.docker.yml ./
COPY --chown=1001:0 data ./data
COPY --chown=1001:0 components ./components
# UnknownWordsFallback réutilise la normalisation de actions/faq.py.
COPY --chown=1001:0 actions ./actions

RUN rasa train --fixed-model-name tsenako

EXPOSE 5005

# L'image a pour point d'entrée `rasa` : seuls les arguments sont donnés ici.
CMD ["run", "--enable-api", "--cors", "*", "--endpoints", "endpoints.docker.yml", "--port", "5005"]
