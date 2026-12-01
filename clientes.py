from flask import Blueprint, flash, redirect, render_template, request, url_for, abort
from auth import login_required
from db import get_db

bp = Blueprint("clientes", __name__, url_prefix="/clientes")


def validar(form):
    nombre = form.get("nombre", "").strip()
    telefono = form.get("telefono", "").strip()
    email = form.get("email", "").strip()
    error = None
    if not nombre:
        error = "El nombre es obligatorio."
    elif email and "@" not in email:
        error = "El email no parece válido."
    return nombre, telefono, email, error


@bp.route("/")
@login_required
def listar():
    q = request.args.get("q", "").strip()
    ver_inactivos = request.args.get("inactivos") == "1"

    sql = "SELECT * FROM clientes WHERE nombre LIKE ?"
    if not ver_inactivos:
        sql += " AND activo = 1"
    sql += " ORDER BY nombre"

    clientes = get_db().execute(sql, (f"%{q}%",)).fetchall()
    return render_template("clientes/listar.html",
                           clientes=clientes, q=q, ver_inactivos=ver_inactivos)


@bp.route("/nuevo", methods=("GET", "POST"))
@login_required
def crear():
    datos = {}
    if request.method == "POST":
        datos = request.form
        nombre, telefono, email, error = validar(request.form)
        if error:
            flash(error)
        else:
            db = get_db()
            db.execute(
                "INSERT INTO clientes (nombre, telefono, email) VALUES (?, ?, ?)",
                (nombre, telefono, email),
            )
            db.commit()
            flash("Cliente creado.")
            return redirect(url_for("clientes.listar"))
    return render_template("clientes/form.html", cliente=None, datos=datos)

def get_cliente(cliente_id):
    cliente = get_db().execute(
        "SELECT * FROM clientes WHERE id = ?", (cliente_id,)
    ).fetchone()
    if cliente is None:
        abort(404)
    return cliente


@bp.route("/<int:cliente_id>")
@login_required
def detalle(cliente_id):
    return render_template("clientes/detalle.html", cliente=get_cliente(cliente_id))


@bp.route("/<int:cliente_id>/editar", methods=("GET", "POST"))
@login_required
def editar(cliente_id):
    cliente = get_cliente(cliente_id)
    datos = cliente
    if request.method == "POST":
        datos = request.form
        nombre, telefono, email, error = validar(request.form)
        if error:
            flash(error)
        else:
            db = get_db()
            db.execute(
                "UPDATE clientes SET nombre = ?, telefono = ?, email = ? WHERE id = ?",
                (nombre, telefono, email, cliente_id),
            )
            db.commit()
            flash("Cliente actualizado.")
            return redirect(url_for("clientes.detalle", cliente_id=cliente_id))
    return render_template("clientes/form.html", cliente=cliente, datos=datos)

def _cambiar_activo(cliente_id, valor):
    get_cliente(cliente_id)          # si no existe, corta con 404
    db = get_db()
    db.execute("UPDATE clientes SET activo = ? WHERE id = ?", (valor, cliente_id))
    db.commit()


@bp.route("/<int:cliente_id>/desactivar", methods=("POST",))
@login_required
def desactivar(cliente_id):
    _cambiar_activo(cliente_id, 0)
    flash("Cliente desactivado.")
    return redirect(url_for("clientes.listar"))


@bp.route("/<int:cliente_id>/reactivar", methods=("POST",))
@login_required
def reactivar(cliente_id):
    _cambiar_activo(cliente_id, 1)
    flash("Cliente reactivado.")
    return redirect(url_for("clientes.listar", inactivos=1))