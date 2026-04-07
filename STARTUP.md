# 🚀 Démarrage de l'Application DeadlineMap

## Configuration Requise

1. ✓ PostgreSQL est installé et en cours d'exécution
2. ✓ Les variables d'environnement sont configurées dans `.env` (DB_NAME=postgres, etc.)
3. ✓ Les tables PostgreSQL existent dans la base de données `postgres`

## Démarrage de l'Application

### Terminal 1: Démarrer le serveur Backend Flask (port 5000)

```bash
cd /Users/metok/PycharmProjects/FlaskProject
source .venv/bin/activate
python3 app.py
```

Vous devriez voir:
```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

### Terminal 2: Démarrer le serveur Frontend (port 3000)

```bash
cd /Users/metok/PycharmProjects/FlaskProject
source .venv/bin/activate
python3 serve_frontend.py
```

Vous devriez voir:
```
============================================================
Frontend Server started on http://127.0.0.1:3000
Serving files from: /Users/metok/PycharmProjects/FlaskProject/frontend
============================================================
```

### Accéder à l'Application

Ouvrez votre navigateur et allez à:
```
http://127.0.0.1:3000
```

## Dépannage des Erreurs CORS

Si vous voyez des erreurs CORS comme:
- "Credentials flag is true, but Access-Control-Allow-Credentials is not 'true'"
- "Fetch API cannot load..."

**C'est résolu!** Les corrections apportées:
1. ✓ Configuration CORS dans `app.py` avec `supports_credentials=True`
2. ✓ Frontend servi via un serveur HTTP (port 3000) au lieu de `file://`
3. ✓ Credentials configurés correctement dans `frontend/app.js`

## Important: Ne pas ouvrir le fichier HTML directement

❌ **Ne faites PAS**: Double-cliquer sur `frontend/index.html`
✅ **Faites**: Utiliser le serveur Flask/Frontend et accéder via `http://127.0.0.1:3000`

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Navigateur (http://127.0.0.1:3000)                │
│  - frontend/index.html                              │
│  - frontend/app.js                                  │
│  - frontend/styles/main.css                         │
└──────────────┬──────────────────────────────────────┘
               │ HTTP + Credentials
               │ (CORS compatible)
               ▼
┌─────────────────────────────────────────────────────┐
│  Flask Backend (http://127.0.0.1:5000)             │
│  - Controllers (etudiant, deadline, source)        │
│  - Services                                         │
│  - Repositories                                     │
└──────────────┬──────────────────────────────────────┘
               │ SQL Queries
               ▼
┌─────────────────────────────────────────────────────┐
│  PostgreSQL (localhost:5432)                        │
│  - Database: postgres                               │
│  - 10 Tables                                        │
└─────────────────────────────────────────────────────┘
```

## Test Rapide

Pour tester l'inscription depuis le terminal:

```bash
curl -X POST http://127.0.0.1:5000/etudiants/inscription \
  -H "Content-Type: application/json" \
  -d '{
    "prenom": "Jean",
    "nom": "Dupont",
    "email": "jean.dupont@example.com",
    "mot_de_passe": "motdepasse123"
  }'
```

