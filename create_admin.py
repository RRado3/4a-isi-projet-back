
import getpass
import sys

from sqlmodel import Session, select

from app.database import engine, init_db
from app.models import User

init_db()

username = sys.argv[1] if len(sys.argv) > 1 else input("Nom d'utilisateur admin : ")
password = getpass.getpass("Mot de passe : ")

with Session(engine) as session:
    if session.exec(select(User).where(User.username == username)).first():
        sys.exit("Ce nom d'utilisateur existe déjà")

    session.add(User(
        username=username,
        password=password,
        is_admin=True
    ))

    session.commit()

print(f"Administrateur '{username}' créé.")
