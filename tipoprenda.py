import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from auth import login_required
from db import get_db

bp = Blueprint("tipos_prenda", __name__, url_prefix="/tipos_prenda")


def validar(form):
    nombre = form.get("nombre", "").strip()
    error = None
    if not nombre:
        error = "El nombre es obligatorio."
    return nombre, error


def nombre_duplicado(nombre, excluir_id=0):
    fila = get_db().execute(
        "SELECT 1 FROM tipos_prenda WHERE lower(nombre) = lower(?) AND id != ?",
        (nombre, excluir_id),
    ).fetchone()
    return fila is not None


def get_tipoprenda(tipoprenda_id):
    tipoprenda = get_db().execute(
        "SELECT * FROM tipos_prenda WHERE id = ?", (tipoprenda_id,)
    ).fetchone()
    if tipoprenda is None:
        abort(404)
    return tipoprenda


@bp.route("/")
@login_required
def listar():
    q = request.args.get("q", "").strip()
    ver_inactivos = request.args.get("inactivos") == "1"

    sql = "SELECT * FROM tipos_prenda WHERE nombre LIKE ?"
    if not ver_inactivos:
        sql += " AND activo = 1"
    sql += " ORDER BY nombre"
    tipos = get_db().execute(sql, (f"%{q}%",)).fetchall()

    filas = get_db().execute(
        """WITH RECURSIVE arbol(id, tipo_prenda_id, nombre, activo, nivel, ruta) AS (
               SELECT id, tipo_prenda_id, nombre, activo, 0, lower(nombre)
               FROM subtipos_prenda
               WHERE padre_id IS NULL AND (? OR activo = 1)
               UNION ALL
               SELECT s.id, s.tipo_prenda_id, s.nombre, s.activo, a.nivel + 1,
                      a.ruta || char(1) || lower(s.nombre)
               FROM subtipos_prenda s JOIN arbol a ON s.padre_id = a.id
               WHERE (? OR s.activo = 1)
           )
           SELECT * FROM arbol ORDER BY tipo_prenda_id, ruta""",
        (int(ver_inactivos), int(ver_inactivos)),
    ).fetchall()

    subtipos_por_tipo = {}
    for fila in filas:
        subtipos_por_tipo.setdefault(fila["tipo_prenda_id"], []).append(fila)

    return render_template("tipos_prenda/listar.html", tipos_prenda=tipos, q=q,
                           ver_inactivos=ver_inactivos,
                           subtipos_por_tipo=subtipos_por_tipo)


@bp.route("/nuevo", methods=("GET", "POST"))
@login_required
def crear():
    datos = {}
    if request.method == "POST":
        datos = request.form
        nombre, error = validar(request.form)
        if not error and nombre_duplicado(nombre):
            error = "Ya existe un tipo de prenda con ese nombre."
        if error:
            flash(error)
        else:
            db = get_db()
            try:
                db.execute("INSERT INTO tipos_prenda (nombre) VALUES (?)", (nombre,))
                db.commit()
            except sqlite3.IntegrityError:
                flash("Ya existe un tipo de prenda con ese nombre.")
            else:
                flash("Tipo de prenda creado.")
                return redirect(url_for("tipos_prenda.listar"))
    return render_template("tipos_prenda/form.html", tipoprenda=None, datos=datos)


@bp.route("/<int:tipoprenda_id>/editar", methods=("GET", "POST"))
@login_required
def editar(tipoprenda_id):
    tipoprenda = get_tipoprenda(tipoprenda_id)
    datos = tipoprenda
    if request.method == "POST":
        datos = request.form
        nombre, error = validar(request.form)
        if not error and nombre_duplicado(nombre, excluir_id=tipoprenda_id):
            error = "Ya existe un tipo de prenda con ese nombre."
        if error:
            flash(error)
        else:
            db = get_db()
            try:
                db.execute(
                    "UPDATE tipos_prenda SET nombre = ? WHERE id = ?",
                    (nombre, tipoprenda_id),
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash("Ya existe un tipo de prenda con ese nombre.")
            else:
                flash("Tipo de prenda actualizado.")
                return redirect(url_for("tipos_prenda.listar"))
    return render_template("tipos_prenda/form.html", tipoprenda=tipoprenda, datos=datos)


def _cambiar_activo(tipoprenda_id, valor):
    get_tipoprenda(tipoprenda_id)          # si no existe, corta con 404
    db = get_db()
    db.execute("UPDATE tipos_prenda SET activo = ? WHERE id = ?", (valor, tipoprenda_id))
    db.commit()


@bp.route("/<int:tipoprenda_id>/desactivar", methods=("POST",))
@login_required
def desactivar(tipoprenda_id):
    _cambiar_activo(tipoprenda_id, 0)
    flash("Tipo de prenda desactivado.")
    return redirect(url_for("tipos_prenda.listar"))


@bp.route("/<int:tipoprenda_id>/reactivar", methods=("POST",))
@login_required
def reactivar(tipoprenda_id):
    _cambiar_activo(tipoprenda_id, 1)
    flash("Tipo de prenda reactivado.")
    return redirect(url_for("tipos_prenda.listar", inactivos=1))