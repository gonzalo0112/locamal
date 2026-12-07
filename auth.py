import functools
import click
from flask import (Blueprint, flash, g, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_db

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.usuario is not None:
        return redirect(url_for("inicio"))
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        usuario = get_db().execute(
            "SELECT * FROM usuarios WHERE username = ?", (username,)
        ).fetchone()

        if usuario is None or not check_password_hash(usuario["password_hash"], password):
            flash("Usuario o contraseña incorrectos.")
        else:
            session.clear()
            session["usuario_id"] = usuario["id"]
            return redirect(url_for("inicio"))

    return render_template("auth/login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@bp.before_app_request #ejecuta cargar_usuario() antes de cada petición, para que g.usuario esté disponible en todas las vistas
def cargar_usuario():
    usuario_id = session.get("usuario_id")
    if usuario_id is None:
        g.usuario = None
    else:
        g.usuario = get_db().execute(
            "SELECT id, username FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()


def login_required(view):
    @functools.wraps(view)
    def vista_protegida(**kwargs):
        if g.usuario is None:
            return redirect(url_for("auth.login"))
        return view(**kwargs)
    return vista_protegida


@click.command("crear-admin")
@click.argument("username")
@click.password_option()
def crear_admin_command(username, password):
    db = get_db()
    db.execute(
        "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
        (username, generate_password_hash(password)),
    )
    db.commit()
    click.echo(f"Administrador '{username}' creado.")