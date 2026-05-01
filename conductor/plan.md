# Plan d'implémentation de Quant Desk Secure

## Objectif
Créer et déployer l'architecture "Quant Desk Secure" en suivant strictement les instructions du fichier `GEMINI.md`.

## Fichiers à créer (définis dans GEMINI.md)
*   **`.env`**: Identifiants et URL de la base de données.
*   **`app/db.py`**: Configuration SQLAlchemy.
*   **`app/schema.py`**: Schéma de la table `trades`.
*   **`app/ingest.py`**: Script d'ingestion CSV avec génération d'ID robuste et clause UPSERT.
*   **`app/metrics.py`**: Requêtes SQL optimisées pour calculer le *Winrate* et le *Profit Factor*.
*   **`app/dashboard.py`**: Application Streamlit affichant les métriques et l'equity curve.
*   **`nginx/nginx.conf`**: Configuration du reverse proxy Nginx avec HTTPS et authentification basique.
*   **`docker-compose.yml`**: Fichier d'orchestration pour lancer PostgreSQL, l'application Python et Nginx.

## Fichiers à inférer et générer (nécessaires au déploiement)
*   **`Dockerfile`**: Pour construire l'image de l'application Python.
*   **`requirements.txt`**: Liste des dépendances Python (`pandas`, `sqlalchemy`, `psycopg2-binary`, `streamlit`).
*   **`nginx/.htpasswd`**: Fichier contenant les identifiants d'accès (utilisateur: `admin`, mot de passe: `admin`).
*   **`certs/cert.pem`** & **`certs/key.pem`**: Certificats SSL auto-signés pour activer le HTTPS.
*   **`data/raw/trades.csv`**: Un fichier CSV de test contenant des données de trading fictives pour valider l'ingestion et le tableau de bord.

## Étapes d'exécution
1.  Créer l'arborescence des dossiers (`app`, `nginx`, `certs`, `data/raw`).
2.  Générer tous les fichiers de code et de configuration.
3.  Générer le fichier `.htpasswd` et les certificats SSL.
4.  Démarrer l'infrastructure via Docker Compose (`docker-compose up --build -d`).
5.  Exécuter le script d'ingestion dans le conteneur de l'application (`docker exec -it quant_desk_secure_app_1 python app/ingest.py`).

## Validation
*   Les conteneurs Docker (PostgreSQL, App, Nginx) démarrent sans erreur.
*   Le script d'ingestion insère les données de test en base de données.
*   L'application est accessible en HTTPS sur le port 443 avec authentification.
