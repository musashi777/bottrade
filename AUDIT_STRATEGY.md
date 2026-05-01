# Audit de Test & Stratégie de Validation - Quant Desk Secure

Cet audit vise à identifier les tests nécessaires pour garantir la fiabilité, la sécurité, et les performances de l'application Quant Desk Secure avant une mise en production.

## 1. Tests Nécessaires à la Mise en Production

### 1.1 Tests Unitaires (Fonctionnels)
L'objectif est de valider chaque composant de manière isolée.
- **Moteur SMC (`app/structure.py`)** :
  - `detect_trend` : Vérifier la détection (uptrend, downtrend, range) avec divers DataFrames.
  - `detect_bos` : Vérifier la détection correcte de Break of Structure haussiers et baissiers.
  - `detect_pullback` : Valider les cas de retour à la moyenne (mean reversion).
  - `detect_order_blocks` : Confirmer que les bougies institutionnelles sont bien captées en mockant l'historique OHLC.
  - `compute_smc_score` : Vérifier le barème de notation.
- **Risk Manager (`app/structure.py`)** :
  - `compute_risk_management` : S'assurer du calcul correct de la taille de position, Take Profit (TP), et Stop Loss (SL) avec divers couples capital/risque. Vérifier les edge cases (risque ou capital à 0, distance de SL à 0).
- **Market Data (`app/market_data.py`)** :
  - Vérifier le comportement en cas d'API indisponible ou de ticker invalide.
  - S'assurer que le nettoyage des DataFrames fonctionne correctement sur les différentes structures renvoyées par `yfinance`.
- **API et Utilitaires (`app/api.py`, `app/ingest.py`)** :
  - Validation des fonctions comme `validate_all` et la génération d'ID cryptographiques `generate_id`.

### 1.2 Tests d'Intégration
L'objectif est de s'assurer que les différents modules communiquent correctement entre eux.
- **API Endpoint (`/webhook`)** : 
  - Simuler des appels au webhook avec `TestClient` (FastAPI).
  - Mock des dépendances externes (`yfinance`) tout en utilisant une base de données de test (ex: PostgreSQL éphémère).
  - Vérifier que le pipeline complet s'exécute : Réception de requête -> Validation -> Fetch Data -> Analyse SMC -> Persistance en Base.
- **Base de données & Persistance (`app/db.py`, `app/schema.py`)** :
  - Vérifier les comportements d'Upsert (`ON CONFLICT DO NOTHING`) pour éviter les doublons avec les `trade_id`.
  - Vérifier la génération des métriques SQL dans `app/metrics.py`.

### 1.3 Tests de Sécurité (SAST & DAST)
- **Authentification & Accès** : Vérifier que Nginx protège bien l'accès avec `.htpasswd` et HTTPS (vérification des certificats).
- **Injection SQL** : S'assurer que les requêtes via SQLAlchemy (surtout dans `metrics.py` utilisant `text()`) sont immunisées contre les injections SQL (passage de paramètres bind au lieu de formatage direct).
- **Secrets** : Scanner avec `trufflehog` ou un équivalent pour s'assurer qu'aucun secret (mots de passe DB) n'est exposé.
- **Analyse Statique** : Utiliser `Bandit` sur le code source Python.

### 1.4 Tests de Performance et de Charge
- **Latence API** : Utiliser `Locust` ou `k6` pour tester `/webhook` sous charge.
- **Requêtes yfinance** : Implémenter un cache (ex: Redis ou in-memory cache) pour éviter le rate-limiting de Yahoo Finance si des requêtes intensives sont faites, et tester son impact.
- **Performance de Base de données** : Vérifier l'impact des requêtes de `app/metrics.py` avec de gros volumes de données (centaines de milliers de lignes) pour envisager l'ajout d'index si nécessaire.

### 1.5 Tests UX et Frontend (End-to-End)
- **Dashboard Streamlit (`app/dashboard.py`)** : 
  - Utiliser `Playwright` ou `Selenium` pour tester les flux utilisateurs (chargement des graphes, interactions).
  - S'assurer que le calcul du Winrate et du Profit Factor s'affiche correctement sans bloquer l'interface.

---

## 2. Stratégie de Validation Automatisée (CI/CD)

Pour assurer la fiabilité du moteur SMC, des calculs de risque et de la persistance, une stratégie d'automatisation via CI (ex: GitHub Actions) est primordiale.

### Étape 1 : Linting & Type Checking
- Exécuter `flake8` ou `ruff` pour la qualité du code.
- Exécuter `mypy` pour s'assurer de la cohérence des types (particulièrement utile pour les entrées/sorties des fonctions SMC).

### Étape 2 : Exécution de la Suite de Tests Automatisés
- Utiliser `pytest` comme framework principal.
- Implémenter des **Fixtures** représentant des données de marché réalistes (structures OHLC de tendance haussière, ranges, order blocks évidents) pour tester les fonctions SMC de manière déterministe, sans dépendre de yfinance.
- Exécuter les tests avec couverture (`pytest-cov`) et imposer un seuil minimum de 80%.

### Étape 3 : Tests d'Intégration via Docker
- Lancer les tests d'intégration en levant temporairement l'environnement Docker-Compose complet (DB + API).
- Injecter des données de test via `app/ingest.py` et vérifier la persistance en base.
- Faire des appels HTTP vers le conteneur de l'API pour s'assurer de sa connectivité avec la DB interne.

### Étape 4 : Audit de Sécurité Automatique
- Intégrer un scanner de vulnérabilités (ex: `safety` pour les dépendances Python, `bandit` pour le code).

### Conclusion
Mettre en place cette structure (via `pytest` et un pipeline CI) permettra de détecter les régressions, surtout au niveau du moteur SMC dont les règles heuristiques peuvent facilement se casser lors d'une mise à jour de logique.
