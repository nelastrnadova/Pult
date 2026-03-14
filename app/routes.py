from datetime import date
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from . import db
from .models import User, Location, Product, LocationProduct

bp = Blueprint("main", __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('main.login'))
        if not current_user.is_admin:
            flash("Nemáte admin oprávnění.")
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route("/")
@login_required
def index():
    return render_template("dashboard.html")  # protected dashboard

@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if User.query.filter_by(username=username).first():
            flash("Uživatelské jméno již existuje.")
            return redirect(url_for("main.register"))
        user = User(username=username)
        # TMP DEBUG DONT PUSH PLSLPSPLSLPSPL
        if username=="nela":
            user = User(username=username, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Registrace úspěšná! Nyní se přihlaste.")
        return redirect(url_for("main.login"))
    return render_template("register.html")

@bp.route("/ping")
def ping():
    return "pong"

@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            return redirect(url_for("main.locations"))
        flash("Neplatné uživatelské jméno nebo heslo.")
    return render_template("login.html")

@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.login"))

@bp.route("/locations")
@login_required
def locations():
    user_locs = current_user.locations.all()
    all_locs = Location.query.order_by(Location.location).all()
    return render_template("locations.html",
                          user_locs=user_locs,
                          all_locs=all_locs,
                          is_admin=current_user.is_admin)  # pass flag

@bp.route("/add_location/<int:loc_id>", methods=["POST"])
@login_required
def add_location(loc_id):
    loc = Location.query.get_or_404(loc_id)
    if loc not in current_user.locations:
        current_user.locations.append(loc)
        db.session.commit()
        flash(f"Přidána lokace: {loc.location}")
    return redirect(url_for("main.locations"))

@bp.route("/remove_location/<int:loc_id>", methods=["POST"])
@login_required
def remove_location(loc_id):
    loc = Location.query.get_or_404(loc_id)
    if loc in current_user.locations:
        current_user.locations.remove(loc)
        db.session.commit()
        flash(f"Odstraněna lokace: {loc.location}")
    return redirect(url_for("main.locations"))


@bp.route("/admin/locations", methods=["GET", "POST"])
@admin_required
@login_required
def admin_locations():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            loc_name = request.form.get("location", "").strip()
            if loc_name and not Location.query.filter_by(location=loc_name).first():
                loc = Location(location=loc_name)
                db.session.add(loc)
                db.session.commit()
                flash(f"Lokace '{loc_name}' vytvořena!")
            else:
                flash("Lokace již existuje nebo je prázdná.")
        elif action == "delete":
            loc_id = request.form.get("loc_id")
            loc = Location.query.get_or_404(loc_id)
            db.session.delete(loc)
            db.session.commit()
            flash(f"Lokace '{loc.location}' smazána!")
        elif action == "update":
            loc_id = request.form.get("loc_id")
            new_name = request.form.get("location", "").strip()
            loc = Location.query.get_or_404(loc_id)
            if new_name and new_name != loc.location:
                if Location.query.filter_by(location=new_name).first():
                    flash("Lokace s tímto jménem již existuje.")
                else:
                    loc.location = new_name
                    db.session.commit()
                    flash(f"Lokace aktualizována na '{new_name}'!")
            else:
                flash("Žádná změna nebo prázdné jméno.")
        return redirect(url_for("main.admin_locations"))

    locations = Location.query.order_by(Location.location).all()
    return render_template("admin_locations.html", locations=locations)

@bp.route("/admin/assign/<int:user_id>/<int:loc_id>", methods=["POST"])
@admin_required
def admin_assign_location(user_id, loc_id):
    user = User.query.get_or_404(user_id)
    loc = Location.query.get_or_404(loc_id)
    if loc not in user.locations:
        user.locations.append(loc)
        db.session.commit()
        flash(f"Přiřazena lokace '{loc.location}' uživateli {user.username}")
    return redirect(url_for("main.admin_users_locations"))

@bp.route("/admin/unassign/<int:user_id>/<int:loc_id>", methods=["POST"])
@admin_required
def admin_unassign_location(user_id, loc_id):
    user = User.query.get_or_404(user_id)
    loc = Location.query.get_or_404(loc_id)
    if loc in user.locations:
        user.locations.remove(loc)
        db.session.commit()
        flash(f"Oddělena lokace '{loc.location}' od {user.username}")
    return redirect(url_for("main.admin_users_locations"))

@bp.route("/admin/users-locations")
@admin_required
def admin_users_locations():
    users = User.query.all()
    all_locations = Location.query.order_by(Location.location).all()
    return render_template("admin_users_locations.html",
                          users=users, all_locations=all_locations)


@bp.route("/admin/products", methods=["GET", "POST"])
@admin_required
def admin_products():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            name = request.form.get("name", "").strip()
            plu = request.form.get("plu", "").strip()
            if name and plu and not Product.query.filter_by(plu=plu).first():
                prod = Product(name=name, plu=plu)
                db.session.add(prod)
                db.session.commit()
                flash(f"Produkt '{name}' vytvořen!")
            else:
                flash("PLU musí být unikátní nebo chybí data.")
        elif action in ["delete", "update"]:
            prod_id = request.form.get("prod_id")
            prod = Product.query.get_or_404(prod_id)
            if action == "delete":
                db.session.delete(prod)
                db.session.commit()
                flash(f"Produkt '{prod.name}' smazán!")
            else:  # update
                new_name = request.form.get("name", "").strip()
                new_plu = request.form.get("plu", "").strip()
                if new_plu != prod.plu and Product.query.filter_by(plu=new_plu).first():
                    flash("PLU již existuje.")
                else:
                    prod.name = new_name or prod.name
                    prod.plu = new_plu or prod.plu
                    db.session.commit()
                    flash("Produkt aktualizován!")
        return redirect(url_for("main.admin_products"))

    products = Product.query.order_by(Product.name).all()
    return render_template("admin_products.html", products=products)


@bp.route("/my-location/<int:loc_id>")
@login_required
def my_location(loc_id):
    location = Location.query.get_or_404(loc_id)
    # Check if user has access to this location
    if location not in current_user.locations.all():
        flash("Nemáte přístup k této lokaci.")
        return redirect(url_for("main.locations"))

    today = date.today()  # Python-side
    products = (db.session.query(LocationProduct)
                .filter_by(location_id=loc_id)
                .order_by(LocationProduct.best_by.asc())
                .all())

    return render_template("my_location.html", location=location, products=products, today=today)


@bp.route("/my-location/<int:loc_id>/add-product")
@login_required
def add_product_form(loc_id):
    location = Location.query.get_or_404(loc_id)
    if location not in current_user.locations.all():
        flash("Nemáte přístup k této lokaci.")
        return redirect(url_for("main.locations"))
    return render_template("add_product_form.html", location=location)


@bp.route("/my-location/<int:loc_id>/confirm-product", methods=["POST"])
@login_required
def confirm_product(loc_id):
    location = Location.query.get_or_404(loc_id)
    if location not in current_user.locations.all():
        return redirect(url_for("main.locations"))

    plu = request.form.get("plu", "").strip().upper()
    best_by_str = request.form.get("best_by")

    product = Product.query.filter_by(plu=plu).first()
    if not product:
        flash("Produkt s PLU neexistuje. Zkontrolujte správnost.")
        return redirect(url_for("main.add_product_form", loc_id=loc_id))

    if not best_by_str:
        flash("Zadejte datum expirace.")
        return redirect(url_for("main.add_product_form", loc_id=loc_id))

    try:
        best_by = date.fromisoformat(best_by_str)
    except ValueError:
        flash("Neplatné datum expirace.")
        return redirect(url_for("main.add_product_form", loc_id=loc_id))

    # Check if already exists
    if LocationProduct.query.filter_by(location_id=loc_id, product_id=product.id).first():
        flash("Tento produkt už v lokaci existuje.")
        return redirect(url_for("main.my_location", loc_id=loc_id))

    return render_template("confirm_product.html",
                           location=location, product=product, best_by=best_by)


@bp.route("/my-location/<int:loc_id>/save-product/<int:prod_id>", methods=["POST"])
@login_required
def save_product(loc_id, prod_id):
    location = Location.query.get_or_404(loc_id)
    product = Product.query.get_or_404(prod_id)
    best_by_str = request.form.get("best_by")

    if location not in current_user.locations.all():
        return redirect(url_for("main.locations"))

    best_by = date.fromisoformat(best_by_str)
    lp = LocationProduct(
        location_id=loc_id,
        product_id=prod_id,
        best_by=best_by
    )
    db.session.add(lp)
    db.session.commit()
    flash(f"Produkt '{product.name}' přidán do {location.location} (exp: {best_by})!")
    return redirect(url_for("main.my_location", loc_id=loc_id))


@bp.route("/my-location/<int:loc_id>/remove-product", methods=["GET", "POST"])
@login_required
def remove_product_form(loc_id):
    location = Location.query.get_or_404(loc_id)
    if location not in current_user.locations.all():
        flash("Nemáte přístup k této lokaci.")
        return redirect(url_for("main.locations"))

    if request.method == "POST":
        plu = request.form.get("plu", "").strip().upper()
        # Find and DELETE directly
        lp = (db.session.query(LocationProduct)
              .join(Product)
              .filter(LocationProduct.location_id == loc_id,
                      Product.plu == plu)
              .first())

        if lp:
            product_name = lp.product_rel.name
            db.session.delete(lp)
            db.session.commit()
            flash(f"✓ Odebrán '{product_name}' z {location.location}")
        else:
            flash("❌ Produkt s PLU v této lokaci nenalezen.")

        return redirect(url_for("main.my_location", loc_id=loc_id))

    return render_template("remove_product_form.html", location=location)


@bp.route("/my-location/<int:loc_id>/search-product", methods=["GET", "POST"])
@login_required
def search_product(loc_id):
    location = Location.query.get_or_404(loc_id)
    if location not in current_user.locations.all():
        flash("Nemáte přístup k této lokaci.")
        return redirect(url_for("main.locations"))

    lp = None
    if request.method == "POST":
        plu = request.form.get("plu", "").strip().upper()
        # Find LocationProduct in THIS location by PLU
        lp = (db.session.query(LocationProduct)
              .join(Product)
              .filter(LocationProduct.location_id == loc_id,
                      Product.plu == plu)
              .first())
        if not lp:
            flash("Produkt s PLU v této lokaci nenalezen.")

    today=date.today()

    return render_template("search_product.html",
                           location=location,
                           location_product=lp,
                           today=today)