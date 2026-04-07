# Deadline Map

Application de centralisation et gestion de deadlines académiques.

## Architecture 3 tiers

```
deadline_map/
├── app.py                          # Point d'entrée Flask (routes HTTP)
├── requirements.txt
├── .env.example
│
├── model/                          # Couche domaine (classes métier corrigées)
│   ├── categorie_deadline.py
│   ├── categorie_ressource.py      # Enum (fichier, bibliothèque, lien)
│   ├── categorie_source.py         # Enum (scolaire, personnel, professionnel)
│   ├── deadline.py                 ★ Bugs corrigés
│   ├── etudiant.py                 ★ Bugs corrigés
│   ├── evenement.py                ★ Bug recursion corrigé
│   ├── priorite.py                 # Enum (Faible, Moyen, Élevée, Urgent)
│   ├── rappel.py                   ★ Bugs corrigés
│   ├── ressource.py                ★ Nom de classe corrigé (était "Rappel")
│   └── source.py                   ★ Bugs récursion corrigés
│
├── utils/                          # Utilitaires transverses
│   ├── database.py                 # Context manager PostgreSQL
│   └── password_utils.py           # Hachage PBKDF2 des mots de passe
│
├── repositories/                   # Couche accès données (SQL)
│   ├── categorie_deadline_repository.py
│   ├── deadline_repository.py
│   ├── etudiant_repository.py
│   ├── evenement_repository.py
│   ├── rappel_repository.py
│   ├── ressource_repository.py
│   └── source_repository.py
│
├── services/                       # Couche logique métier
│   ├── deadline_service.py
│   ├── etudiant_service.py
│   ├── evenement_service.py
│   └── source_service.py
│
└── controllers/                    # Couche présentation (HTTP)
    ├── deadline_controller.py
    ├── etudiant_controller.py
    └── source_controller.py
```

## Bugs corrigés dans les classes modèle

| Fichier original | Bug | Correction |
|---|---|---|
| `Deadline.py` | `ajouter_sous_deadline()` ajoutait `self` au lieu de l'argument | Correction du paramètre |
| `Deadline.py` | `modifier_sous_deadline()` corps vide | Implémentation complète |
| `Deadline.py` | `supprimer_rappel()` récursion infinie | `self._rappels.remove(rappel)` |
| `Etudiant.py` | `modifier_deadline()` accède à `.dl_id` (inexistant) | Utilise `get_deadline_id()` |
| `Etudiant.py` | `filtre_deadline()` lambda incorrecte | Tri par `get_date_echeance()` |
| `Etudiant.py` | `__init__` ajoute une seule deadline/source | Liste initialisée correctement |
| `Evenement.py` | `transformer_en_deadline()` récursion infinie | Délégué à `EvenementService` |
| `Rappel.py` | Pas de setters, `modifier()` incomplet | Setters + modifier(date, message) |
| `Ressource.py` | Classe nommée `Rappel` par erreur | Renommée `Ressource` |
| `Source.py` | `s_abonner()` / `se_desabonner()` récursions infinies | `self._etat = True/False` |
| `CategorieSource.py` | Fautes d'orthographe (`personel`, `profesionnel`) | Corrigées |

## Installation

```bash
# 1. Cloner et installer les dépendances
pip install -r requirements.txt

# 2. Configurer la base de données
cp .env.example .env
# Éditer .env avec vos paramètres PostgreSQL

# 3. Initialiser le schéma SQL
psql -U postgres -d deadline_map -f sql/schema.sql

# 4. Lancer l'application
python app.py
```

## Routes API principales

### Étudiants
| Méthode | Route | Description |
|---|---|---|
| POST | `/etudiants/inscription` | Créer un compte |
| POST | `/etudiants/connexion` | Se connecter |
| GET | `/etudiants/<id>` | Voir son profil |
| PUT | `/etudiants/<id>` | Modifier son profil |
| DELETE | `/etudiants/<id>` | Supprimer son compte |

### Deadlines
| Méthode | Route | Description |
|---|---|---|
| POST | `/etudiants/<id>/deadlines` | Créer une deadline |
| GET | `/etudiants/<id>/deadlines` | Lister les deadlines (filtres: debut/fin, categorie_id) |
| GET | `/etudiants/<id>/deadlines/visualiser?format=liste\|calendrier\|gantt` | Visualiser |
| PUT | `/deadlines/<id>` | Modifier une deadline |
| DELETE | `/deadlines/<id>` | Supprimer une deadline |

### Sous-deadlines
| Méthode | Route | Description |
|---|---|---|
| POST | `/deadlines/<parent_id>/sous-deadlines` | Ajouter une sous-deadline |
| GET | `/deadlines/<parent_id>/sous-deadlines` | Lister les sous-deadlines |
| DELETE | `/deadlines/<parent_id>/sous-deadlines/<enfant_id>` | Supprimer |

### Rappels
| Méthode | Route | Description |
|---|---|---|
| POST | `/deadlines/<id>/rappels` | Ajouter un rappel |
| GET | `/deadlines/<id>/rappels` | Lister les rappels |
| PUT | `/rappels/<id>` | Modifier un rappel |
| DELETE | `/rappels/<id>` | Supprimer un rappel |

### Ressources
| Méthode | Route | Description |
|---|---|---|
| POST | `/deadlines/<id>/ressources` | Ajouter une ressource |
| GET | `/deadlines/<id>/ressources` | Lister les ressources |
| DELETE | `/deadlines/<id>/ressources/<rid>` | Supprimer |

### Sources iCal
| Méthode | Route | Description |
|---|---|---|
| POST | `/etudiants/<id>/sources` | S'abonner à une source |
| GET | `/etudiants/<id>/sources` | Lister ses sources |
| DELETE | `/etudiants/<id>/sources/<source_id>` | Se désabonner |
| PUT | `/sources/<id>` | Modifier une source |
| POST | `/sources/<id>/synchroniser` | Synchroniser le calendrier iCal |
| GET | `/sources/<id>/evenements` | Voir les événements d'une source |
| POST | `/evenements/<id>/transformer` | Convertir un événement en deadline |
