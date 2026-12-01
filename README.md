# 4a-isi-projet-back
Back-end FastAPI de l'application Pol-eat-heck.
```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as Front (HTML/JS)
    participant B as Back (FastAPI)
    participant D as SQLite

    U->>F: saisit identifiants
    F->>B: POST /api/login (username, password)
    B->>D: SELECT user WHERE username
    D-->>B: user + password
    B->>B: vérifie le mot de passe
    B-->>F: réponse connexion (username, is_admin)

    U->>F: valide son panier
    F->>B: POST /api/orders (HTTP Basic)
    B->>D: vérifie les identifiants utilisateur
    D-->>B: user + password
    B->>B: vérifie utilisateur, blocage, fermeture et stock
    B->>D: INSERT orders / orderitem, UPDATE stock
    D-->>B: confirmation
    B-->>F: commande enregistrée
```

## Collaborateurs
- rrado3
- esirem-chassel (enseignant)

## Autres dépôts
- DB : https://github.com/rrado3/4a-isi-projet-db
- Front : https://github.com/rrado3/4a-isi-projet-front

## Commandes utiles
### Créer un venv
py -m venv .venv
### Activer le venv
.\.venv\Scripts\Activate.ps1 (Powershell)
Si bloqué : .\.venv\Scripts\python.exe

Ou : source .venv/Scripts/activate (Git Bash)

### Installer les dépendances
pip install -r requirements.txt
Si le venv n'est pas activé :  .\.venv\Scripts\python.exe -m pip install -r requirements.txt

### Créer admin
python create_admin.py admin
Si le venv n'est pas activé : .\.venv\Scripts\python.exe create_admin.py admin

### Démarrer FastAPI
fastapi dev app/main.py
Si le venv n'est pas activé : .\.venv\Scripts\python.exe -m fastapi dev app/main.py