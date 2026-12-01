
import os
from contextlib import asynccontextmanager
from datetime import date

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select

from app.database import get_session, init_db
from app.models import Closure, Menu, MenuProduct, Orders, OrderItem, Product, User
from app.schemas import (
    BlockIn, ClosureIn, LoginIn, MenuIn, OrderIn, PasswordChangeIn,
    ProductIn, ProductUpdateIn, UserCreateIn
)
from app.security import generate_password, verify_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Pol-eat-heck", version="0.1", lifespan=lifespan)
router = APIRouter(prefix="/api")

security = HTTPBasic()


def get_current_user(
    credentials: HTTPBasicCredentials = Depends(security),
    session: Session = Depends(get_session)
) -> User:

    user = session.exec(
        select(User).where(User.username == credentials.username)
    ).first()

    if user is None or not verify_password(
        credentials.password, user.password
    ):
        raise HTTPException(401, "Identifiants incorrects")

    if user.is_blocked:
        raise HTTPException(403, "Compte bloqué")

    return user


def get_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(403, "Réservé aux administrateurs")
    return user


@router.post("/login", summary="Connexion")
def login(data: LoginIn, session: Session = Depends(get_session)):

    user = session.exec(
        select(User).where(User.username == data.username)
    ).first()

    if user is None or not verify_password(data.password, user.password):
        raise HTTPException(401, "Identifiants incorrects")

    if user.is_blocked:
        raise HTTPException(403, "Compte bloqué")

    return {
        "username": user.username,
        "is_admin": user.is_admin
    }


@router.patch("/users/me/password", summary="Changer son mot de passe")
def change_password(
    data: PasswordChangeIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not verify_password(data.old_password, user.password):
        raise HTTPException(400, "Ancien mot de passe incorrect")

    user.password = data.new_password
    session.add(user)
    session.commit()

    return {"detail": "Mot de passe modifié"}


@router.get("/users", summary="Lister les utilisateurs (admin)")
def list_users(
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    users = session.exec(select(User)).all()

    return [
        {
            "id": u.id,
            "username": u.username,
            "is_admin": u.is_admin,
            "is_blocked": u.is_blocked
        }
        for u in users
    ]


@router.post("/users", summary="Créer un compte utilisateur (admin)")
def create_user(
    data: UserCreateIn,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    if session.exec(
        select(User).where(User.username == data.username)
    ).first():
        raise HTTPException(409, "Nom d'utilisateur déjà pris")

    password = generate_password()

    session.add(User(
        username=data.username,
        password=password
    ))

    session.commit()

    return {
        "username": data.username,
        "password": password
    }


@router.patch("/users/{user_id}/block", summary="Bloquer / débloquer un utilisateur (admin)")
def block_user(
    user_id: int,
    data: BlockIn,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    user = session.get(User, user_id)

    if user is None:
        raise HTTPException(404, "Utilisateur introuvable")

    user.is_blocked = data.blocked
    session.add(user)
    session.commit()

    return {
        "id": user.id,
        "is_blocked": user.is_blocked
    }


@router.get("/products", summary="Lister les produits (public)")
def list_products(session: Session = Depends(get_session)):
    return session.exec(select(Product)).all()


@router.post("/products", summary="Créer un produit (admin)")
def create_product(
    data: ProductIn,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    product = Product(**data.model_dump())

    session.add(product)
    session.commit()
    session.refresh(product)

    return product


@router.patch("/products/{product_id}", summary="Modifier un produit / son stock (admin)")
def update_product(
    product_id: int,
    data: ProductUpdateIn,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(404, "Produit introuvable")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    session.add(product)
    session.commit()
    session.refresh(product)

    return product


@router.delete("/products/{product_id}", summary="Supprimer un produit (admin)")
def delete_product(
    product_id: int,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(404, "Produit introuvable")

    for link in session.exec(
        select(MenuProduct).where(MenuProduct.product_id == product_id)
    ):
        session.delete(link)

    session.delete(product)
    session.commit()

    return {"detail": "Produit supprimé"}


def menu_to_dict(menu: Menu, session: Session) -> dict:
    links = session.exec(
        select(MenuProduct).where(MenuProduct.menu_id == menu.id)
    ).all()

    products = [
        session.get(Product, link.product_id)
        for link in links
    ]

    return {
        **menu.model_dump(),
        "products": [p.name for p in products if p]
    }


@router.get("/menus", summary="Lister les menus (public)")
def list_menus(session: Session = Depends(get_session)):
    return [
        menu_to_dict(m, session)
        for m in session.exec(select(Menu)).all()
    ]


@router.post("/menus", summary="Créer un menu (admin)")
def create_menu(
    data: MenuIn,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):

    if data.end_date < data.start_date:
        raise HTTPException(400, "La date de fin précède la date de début")

    menu = Menu(**data.model_dump(exclude={"product_ids"}))

    session.add(menu)
    session.flush()

    for pid in data.product_ids:
        if session.get(Product, pid) is None:
            session.rollback()
            raise HTTPException(404, f"Produit {pid} introuvable")

        session.add(MenuProduct(
            menu_id=menu.id,
            product_id=pid
        ))

    session.commit()

    return menu_to_dict(menu, session)


@router.delete("/menus/{menu_id}", summary="Supprimer un menu (admin)")
def delete_menu(
    menu_id: int,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    menu = session.get(Menu, menu_id)

    if menu is None:
        raise HTTPException(404, "Menu introuvable")

    for link in session.exec(
        select(MenuProduct).where(MenuProduct.menu_id == menu_id)
    ):
        session.delete(link)

    session.delete(menu)
    session.commit()

    return {"detail": "Menu supprimé"}


@router.get("/closures", summary="Lister les jours de fermeture (public)")
def list_closures(session: Session = Depends(get_session)):
    return session.exec(
        select(Closure).order_by(Closure.day)
    ).all()


@router.post("/closures", summary="Ajouter un jour de fermeture (admin)")
def create_closure(
    data: ClosureIn,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):

    closure = Closure(**data.model_dump())

    session.add(closure)
    session.commit()
    session.refresh(closure)

    return closure


@router.delete("/closures/{closure_id}", summary="Supprimer un jour de fermeture (admin)")
def delete_closure(
    closure_id: int,
    _: User = Depends(get_admin),
    session: Session = Depends(get_session)
):
    closure = session.get(Closure, closure_id)

    if closure is None:
        raise HTTPException(404, "Introuvable")

    session.delete(closure)
    session.commit()

    return {"detail": "Supprimé"}


@router.post("/orders", summary="Passer une commande (utilisateur connecté)")
def create_order(
    data: OrderIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not data.items:
        raise HTTPException(400, "Commande vide")

    if data.pickup_date < date.today():
        raise HTTPException(400, "Date de retrait dans le passé")

    if session.exec(
        select(Closure).where(Closure.day == data.pickup_date)
    ).first():
        raise HTTPException(400, "Nous sommes fermés")

    order = Order(
        user_id=user.id,
        pickup_date=data.pickup_date
    )

    session.add(order)
    session.flush()

    for item in data.items:

        if item.quantity < 1:
            session.rollback()
            raise HTTPException(400, "Quantité invalide")

        if item.product_id is not None:
            product = session.get(Product, item.product_id)

            if product is None or not product.is_available or product.stock < item.quantity:
                session.rollback()
                raise HTTPException(
                    400,
                    f"Produit {item.product_id} indisponible ou stock insuffisant"
                )

            product.stock -= item.quantity
            session.add(product)

        elif item.menu_id is not None:
            menu = session.get(Menu, item.menu_id)

            if menu is None or not (
                menu.start_date <= data.pickup_date <= menu.end_date
            ):
                session.rollback()
                raise HTTPException(
                    400,
                    f"Menu {item.menu_id} non disponible à cette date"
                )

        else:
            session.rollback()
            raise HTTPException(400, "Il faut un product_id ou un menu_id")

        session.add(OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            menu_id=item.menu_id,
            quantity=item.quantity
        ))

    session.commit()

    return {
        "id": order.id,
        "detail": "Commande enregistrée, paiement au retrait"
    }


@router.get("/orders/me", summary="Mes commandes")
def my_orders(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    orders = session.exec(
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.pickup_date.desc())
    ).all()

    result = []

    for order in orders:
        items = []

        for it in session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        ).all():

            obj = (
                session.get(Product, it.product_id)
                if it.product_id
                else session.get(Menu, it.menu_id)
            )

            items.append({
                "name": obj.name if obj else "(supprimé)",
                "quantity": it.quantity
            })

        result.append({
            **order.model_dump(),
            "items": items
        })

    return result


app.include_router(router)



if os.path.isdir("front"):
    app.mount(
        "/",
        StaticFiles(directory="front", html=True),
        name="front"
    )
