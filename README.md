# 🛡️ Quant Desk Secure

Quant Desk Secure est une station de trading algorithmique professionnelle conçue pour les traders utilisant les concepts de **Smart Money Concepts (SMC)**. L'application combine l'analyse de structure de marché en temps réel, la gestion du risque mathématique et un journal de bord sécurisé.

## 🚀 Fonctionnalités Clés

*   **📈 Analyse de Marché en Temps Réel** : Intégration directe avec Yahoo Finance pour récupérer les données de prix réelles (Forex, Crypto, Actions).
*   **🧠 Moteur SMC Multi-Timeframe** : 
    *   Alignement de tendance HTF (H1) et LTF (M5/M1).
    *   Détection automatique des **Order Blocks** (zones institutionnelles).
    *   Identification des **BOS (Break of Structure)**.
*   **📊 Scoring de Probabilité** : Chaque setup est noté de 0 à 10 en fonction des confluences structurelles détectées.
*   **🛡️ Risk Manager Intégré** : Calcul automatique de la taille de position (Lots) en fonction de votre capital et du risque (%) souhaité.
*   **📉 Dashboard Analytique** : Visualisation de la courbe d'équité, du Winrate et du Profit Factor.
*   **📋 Journal de Trading & Export PDF** : Enregistrement des trades et génération de rapports de performance professionnels.
*   **🔐 Sécurité Maximale** : Architecture Docker isolée, accès HTTPS et authentification basique.

## 🛠️ Architecture Technique

*   **Frontend** : Streamlit (Python)
*   **Backend / API** : FastAPI (Python)
*   **Base de Données** : PostgreSQL 15
*   **Proxy / Sécurité** : Nginx (SSL + Auth Basic)
*   **Conteneurisation** : Docker & Docker Compose
*   **Données Marché** : yfinance API
*   **Visualisation** : Plotly

## 📦 Installation & Lancement

### Prérequis
*   Docker & Docker Compose installés.
*   Port 443 disponible sur votre machine.

### Lancement
1.  Clonez le dépôt.
2.  Lancez l'infrastructure :
    ```bash
    docker-compose up --build -d
    ```
3.  Accédez à l'interface via : `https://localhost` (ou l'IP de votre serveur).
4.  Identifiants par défaut : `admin` / `admin`.

## 📋 Utilisation du Live Desk

1.  Renseignez votre capital actuel et votre risque par trade.
2.  Entrez un symbole (ex: `BTC-USD`, `EURUSD=X`, `NQ=F`).
3.  Cliquez sur **"Lancer la Recherche"**.
4.  Analysez visuellement les zones et le score de probabilité.
5.  Si le setup vous convient, cliquez sur **"Confirmer et Log ce Trade"**.

## 🛡️ Sécurité
Les certificats SSL sont générés automatiquement lors du premier déploiement dans le dossier `certs/`. Le fichier `.htpasswd` protège l'accès à l'API et au Dashboard.

---
*Développé pour les traders sérieux qui exigent une exécution sans émotion et une gestion du risque mathématique.*
