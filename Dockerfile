# 1. On utilise une image officielle Java légère
FROM eclipse-temurin:17-jre-alpine

# 2. Définition des variables de version de Fuseki
ENV FUSEKI_VERSION=4.9.0
ENV FUSEKI_HOME=/jena-fuseki
ENV FUSEKI_BASE=/fuseki-base

# 3. Installation des outils nécessaires et téléchargement de Fuseki
RUN apk add --no-cache curl bash \
    && curl -sS https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-${FUSEKI_VERSION}.tar.gz | tar -xzf - \
    && mv apache-jena-fuseki-${FUSEKI_VERSION} ${FUSEKI_HOME}

# 4. Exposition du port réseau par défaut de Fuseki
EXPOSE 3030

WORKDIR ${FUSEKI_HOME}

# 5. Commande de démarrage (Mode mémoire ou chargement de configuration)
CMD ["./fuseki-server", "--mem", "/periodo"]