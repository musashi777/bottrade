# ⚡ QUANT DESK PRO ULTIMATE

**Quant Desk Pro** est une station de trading algorithmique de grade institutionnel. Conçue pour les traders exigeants, elle transforme les concepts complexes du **Smart Money (SMC)** en outils de décision visuels, mathématiques et sécurisés.

---

## 💎 Fonctionnalités Premium

### 🧠 Intelligence SMC Avancée
*   **Multi-Timeframe Validation (MTF)** : Analyse automatique de la confluence entre la tendance de fond (H1) et la structure locale (M5/M1).
*   **Institutional Zones (OB & FVG)** : 
    *   Détection automatique des **Order Blocks** (zones d'accumulation).
    *   Identification des **Fair Value Gaps (FVG)** comme aimants à prix.
*   **Scoring de Probabilité** : Algorithme de notation (0-10) basé sur l'alignement des tendances, la force des cassures (BOS) et la proximité des zones institutionnelles.

### 🛡️ Gestion du Risque (Real-World Risk Manager)
*   **Position Sizing de Précision** : Calcul automatique des lots en fonction de votre capital réel (dès 1€) et de votre % de risque souhaité.
*   **Visualisation Interactive** : Affichage dynamique des lignes de **Stop Loss (SL)** et **Take Profit (TP)** directement sur les graphiques chandeliers.

### 📊 Suite d'Audit Professionnelle
*   **Espérance Mathématique (Expectancy)** : Calcul en temps réel de votre profit moyen attendu par trade.
*   **Performance Analytics** : Courbe d'équité interactive avec filtres de dates pour isoler vos sessions de trading.
*   **Export PDF Pro** : Génération de rapports de performance audités, prêts pour l'archivage ou la conformité.

### 🎨 Design & Ergonomie (Next-Gen UI)
*   **Interface Glassmorphism** : Design moderne, sombre et immersif, optimisé pour réduire la fatigue oculaire.
*   **Full Responsive (PC/Mobile)** : Une station de trading qui s'adapte parfaitement à votre smartphone pour une surveillance en déplacement.
*   **Market Scanner** : Scannez vos actifs favoris (Crypto, Forex, Indices) en un clic pour identifier les meilleures opportunités du moment.

---

## 🛠️ Stack Technique

*   **Frontend** : Streamlit (Python) + Custom CSS Media Queries.
*   **Visualisation** : Plotly HD (Candlesticks, Gauges, Area Charts).
*   **Backend** : FastAPI (Python 3.9) + Uvicorn.
*   **Base de Données** : PostgreSQL 15 (Persistance certifiée).
*   **Data Engine** : yfinance (Données de marché mondiales réelles).
*   **Reporting** : fpdf2 (Génération de PDF binaires haute fidélité).
*   **Infrastructure** : Docker & Docker Compose.

---

## 🚀 Installation Rapide

1.  **Prérequis** : Docker et Git installés.
2.  **Déploiement** :
    ```bash
    git clone https://github.com/musashi777/bottrade.git
    cd bottrade
    docker-compose up --build -d
    ```
3.  **Accès** : `https://localhost`
4.  **Identifiants** : `admin` / `admin`

---

## 🧪 Certification & Tests
L'application inclut une suite de **tests automatisés** (11/11 passés) validant :
*   La précision mathématique du moteur de risque.
*   La robustesse de la logique de détection de tendance.
*   L'intégrité de la base de données et de l'API.

Pour lancer les tests :
```bash
docker-compose exec api pytest tests/
```

---
*Développé pour la performance, validé par les chiffres, sécurisé par Docker.*
