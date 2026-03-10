# Base de données utilisateur liée aux données Valorant

Ce projet crée une base SQLite pour gérer des utilisateurs et les relier à des données Valorant (agents, cartes et favoris).

## Fonctionnalités

- Création d'une base SQLite locale (`valorant_users.db`).
- Table `users` pour les utilisateurs du site.
- Tables `valorant_agents` et `valorant_maps` alimentées depuis l'API publique Valorant (avec fallback local en cas de blocage réseau).
- Tables de liaison (`user_favorite_agents`, `user_favorite_maps`) pour les préférences utilisateur.
- Script de seed qui crée un utilisateur exemple et lui assigne des favoris.

## Prérequis

- Python 3.10+

## Utilisation

```bash
python app.py init-db
python app.py sync-valorant-data
python app.py seed-demo
python app.py show-user --email joueur@example.com
```

## Schéma simplifié

- `users(id, username, email, riot_tag, created_at)`
- `valorant_agents(id, uuid, name, role, icon_url, updated_at)`
- `valorant_maps(id, uuid, name, splash_url, updated_at)`
- `user_favorite_agents(user_id, agent_id, added_at)`
- `user_favorite_maps(user_id, map_id, added_at)`

Cela permet de relier les comptes utilisateur du site aux entités du jeu Valorant pour afficher des profils, préférences et statistiques enrichies.
