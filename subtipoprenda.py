import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from auth import login_required
from db import get_db

bp = Blueprint("subtipos_prenda", __name__,
               url_prefix="/tipos_prenda/<int:tipoprenda_id>/subtipos")


def get_tipo(tipoprenda_id):
    tipo = get_db().execute(
        "SELECT * FROM tipos_prenda WHERE id = ?", (tipoprenda_id,)
    ).fetchone()
    if tipo is None:
        abort(404)
    return tipo


def get_subtipo(tipoprenda_id, subtipo_id):
    subtipo = get_db().execute(
        "SELECT * FROM subtipos_prenda WHERE id = ? AND tipo_prenda_id = ?",
        (subtipo_id, tipoprenda_id),
    ).fetchone()
    if subtipo is None:
        abort(404)
    return subtipo


def get_padre(tipoprenda_id):
    padre_id = request.args.get("padre", type=int)
    if padre_id is None:
        return None
    return get_subtipo(tipoprenda_id, padre_id)


def ancestros(subtipo_id):
    return get_db().execute(
        """WITH RECURSIVE camino(id, nombre, padre_id, nivel) AS (
               SELECT id, nombre, padre_id, 0 FROM subtipos_prenda WHERE id = ?
               UNION ALL
               SELECT s.id, s.nombre, s.padre_id, c.nivel + 1
               FROM subtipos_prenda s JOIN camino c ON s.id = c.padre_id
           )
           SELECT id, nombre FROM camino ORDER BY nivel DESC""",
        (subtipo_id,),
    ).fetchall()


def validar(form):
    nombre = form.get("nombre", "").strip()
    error = None
    if not nombre:
        error = "El nombre es obligatorio."
    return nombre, error


def nombre_duplicado(tipoprenda_id, padre_id, nombre, excluir_id=0):
    fila = get_db().execute(
        """SELECT 1 FROM subtipos_prenda
           WHERE tipo_prenda_id = ? AND padre_id IS ?
             AND lower(nombre) = lower(?) AND id != ?""",
        (tipoprenda_id, padre_id, nombre, excluir_id),
    ).fetchone()
    return fila is not None


@bp.route("/")
@login_required
def listar(tipoprenda_id):
    tipo = get_tipo(tipoprenda_id)
    padre = get_padre(tipoprenda_id)
    padre_id = padre["id"] if padre else None
    ver_inactivos = request.args.get("inactivos") == "1"

    sql = """SELECT s.*,
                    (SELECT COUNT(*) FROM subtipos_prenda h
                     WHERE h.padre_id = s.id) AS n_hijos
             FROM subtipos_prenda s
             WHERE s.tipo_prenda_id = ? AND s.padre_id IS ?"""
    if not ver_inactivos:
        sql += " AND s.activo = 1"
    sql += " ORDER BY s.nombre"

    subtipos = get_db().execute(sql, (tipoprenda_id, padre_id)).fetchall()
    camino = ancestros(padre_id) if padre else []
    return render_template("subtipos_prenda/listar.html", tipo=tipo, padre=padre,
                           camino=camino, subtipos=subtipos,
                           ver_inactivos=ver_inactivos)


@bp.route("/nuevo", methods=("GET", "POST"))
@login_required
def crear(tipoprenda_id):
    tipo = get_tipo(tipoprenda_id)
    padre = get_padre(tipoprenda_id)
    padre_id = padre["id"] if padre else None
    datos = {}
    if request.method == "POST":
        datos = request.form
        nombre, error = validar(request.form)
        if not error and nombre_duplicado(tipoprenda_id, padre_id, nombre):
            error = "Ya existe un subtipo con ese nombre en este nivel."
        if error:
            flash(error)
        else:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO subtipos_prenda (tipo_prenda_id, padre_id, nombre) "
                    "VALUES (?, ?, ?)",
                    (tipoprenda_id, padre_id, nombre),
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash("Ya existe un subtipo con ese nombre en este nivel.")
            else:
                flash("Subtipo creado.")
                return redirect(url_for("subtipos_prenda.listar",
                                        tipoprenda_id=tipoprenda_id, padre=padre_id))
    return render_template("subtipos_prenda/form.html", tipo=tipo, padre=padre,
                           padre_id=padre_id, subtipo=None, datos=datos)


@bp.route("/<int:subtipo_id>/editar", methods=("GET", "POST"))
@login_required
def editar(tipoprenda_id, subtipo_id):
    tipo = get_tipo(tipoprenda_id)
    subtipo = get_subtipo(tipoprenda_id, subtipo_id)
    padre_id = subtipo["padre_id"]
    padre = get_subtipo(tipoprenda_id, padre_id) if padre_id else None
    datos = subtipo
    if request.method == "POST":
        datos = request.form
        nombre, error = validar(request.form)
        if not error and nombre_duplicado(tipoprenda_id, padre_id, nombre,
                                          excluir_id=subtipo_id):
            error = "Ya existe un subtipo con ese nombre en este nivel."
        if error:
            flash(error)
        else:
            db = get_db()
            try:
                db.execute("UPDATE subtipos_prenda SET nombre = ? WHERE id = ?",
                           (nombre, subtipo_id))
                db.commit()
            except sqlite3.IntegrityError:
                flash("Ya existe un subtipo con ese nombre en este nivel.")
            else:
                flash("Subtipo actualizado.")
                return redirect(url_for("subtipos_prenda.listar",
                                        tipoprenda_id=tipoprenda_id, padre=padre_id))
    return render_template("subtipos_prenda/form.html", tipo=tipo, padre=padre,
                           padre_id=padre_id, subtipo=subtipo, datos=datos)


def _cambiar_activo(tipoprenda_id, subtipo_id, valor):
    subtipo = get_subtipo(tipoprenda_id, subtipo_id)   # 404 si no existe o es de otro tipo
    db = get_db()
    db.execute("UPDATE subtipos_prenda SET activo = ? WHERE id = ?", (valor, subtipo_id))
    db.commit()
    return subtipo["padre_id"]


@bp.route("/<int:subtipo_id>/desactivar", methods=("POST",))
@login_required
def desactivar(tipoprenda_id, subtipo_id):
    padre_id = _cambiar_activo(tipoprenda_id, subtipo_id, 0)
    flash("Subtipo desactivado.")
    return redirect(url_for("subtipos_prenda.listar",
                            tipoprenda_id=tipoprenda_id, padre=padre_id))


@bp.route("/<int:subtipo_id>/reactivar", methods=("POST",))
@login_required
def reactivar(tipoprenda_id, subtipo_id):
    padre_id = _cambiar_activo(tipoprenda_id, subtipo_id, 1)
    flash("Subtipo reactivado.")
    return redirect(url_for("subtipos_prenda.listar", tipoprenda_id=tipoprenda_id,
                            padre=padre_id, inactivos=1))