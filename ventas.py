from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from auth import login_required
from db import get_db

bp = Blueprint("ventas", __name__, url_prefix="/ventas")

FORMAS_PAGO = ("Efectivo", "Transferencia", "Tarjeta")


def clientes_activos():
    return get_db().execute(
        "SELECT id, nombre FROM clientes WHERE activo = 1 ORDER BY nombre"
    ).fetchall()


def tipos_activos():
    return get_db().execute(
        "SELECT id, nombre FROM tipos_prenda WHERE activo = 1 ORDER BY nombre"
    ).fetchall()


def subtipos_disponibles():
    """Subtipos vendibles: él, todos sus ancestros y su tipo están activos."""
    return get_db().execute(
        """WITH RECURSIVE disp(id, tipo_prenda_id, etiqueta) AS (
               SELECT s.id, s.tipo_prenda_id, s.nombre
               FROM subtipos_prenda s
               JOIN tipos_prenda t ON t.id = s.tipo_prenda_id
               WHERE s.padre_id IS NULL AND s.activo = 1 AND t.activo = 1
               UNION ALL
               SELECT h.id, h.tipo_prenda_id, d.etiqueta || ' › ' || h.nombre
               FROM subtipos_prenda h JOIN disp d ON h.padre_id = d.id
               WHERE h.activo = 1
           )
           SELECT * FROM disp ORDER BY tipo_prenda_id, etiqueta"""
    ).fetchall()


def leer_lineas(form):
    """Arma una lista de renglones a partir de los campos repetidos del form."""
    campos = zip(form.getlist("tipo_id"), form.getlist("subtipo_id"),
                 form.getlist("descripcion"), form.getlist("cantidad"),
                 form.getlist("precio"))
    lineas = []
    for tipo_id, subtipo_id, descripcion, cantidad, precio in campos:
        linea = {"tipo_id": tipo_id, "subtipo_id": subtipo_id,
                 "descripcion": descripcion.strip(),
                 "cantidad": cantidad.strip(), "precio": precio.strip()}
        if tipo_id or linea["descripcion"] or linea["cantidad"] or linea["precio"]:
            lineas.append(linea)       # los renglones totalmente vacíos se ignoran
    return lineas


def validar(form, lineas):
    """Devuelve (error, renglones_limpios). Si hay error, el segundo valor es None."""
    try:
        date.fromisoformat(form.get("fecha", ""))
    except ValueError:
        return "La fecha no es válida.", None

    if form.get("cliente_id", type=int) not in {c["id"] for c in clientes_activos()}:
        return "Elegí un cliente.", None
    if form.get("forma_pago") not in FORMAS_PAGO:
        return "Elegí una forma de pago.", None
    if not lineas:
        return "Agregá al menos una prenda.", None

    tipos_ok = {t["id"] for t in tipos_activos()}
    subtipos_ok = {(s["id"], s["tipo_prenda_id"]) for s in subtipos_disponibles()}

    limpias = []
    for n, l in enumerate(lineas, start=1):
        try:
            tipo_id = int(l["tipo_id"])
            cantidad = int(l["cantidad"])
            precio = int(l["precio"])
            subtipo_id = int(l["subtipo_id"]) if l["subtipo_id"] else None
        except ValueError:
            return f"Prenda {n}: revisá tipo, cantidad y precio.", None
        if tipo_id not in tipos_ok:
            return f"Prenda {n}: el tipo no es válido.", None
        if subtipo_id is not None and (subtipo_id, tipo_id) not in subtipos_ok:
            return f"Prenda {n}: el subtipo no corresponde al tipo.", None
        if cantidad < 1:
            return f"Prenda {n}: la cantidad debe ser al menos 1.", None
        if precio < 0:
            return f"Prenda {n}: el precio no puede ser negativo.", None
        limpias.append((tipo_id, subtipo_id, l["descripcion"], cantidad, precio))
    return None, limpias


@bp.route("/nueva", methods=("GET", "POST"))
@login_required
def crear():
    datos = {"fecha": date.today().isoformat()}
    lineas = [{}]
    if request.method == "POST":
        datos = request.form
        lineas = leer_lineas(request.form) or [{}]
        error, limpias = validar(request.form, lineas)
        if error:
            flash(error)
        else:
            total = sum(l[3] * l[4] for l in limpias)      # cantidad * precio
            db = get_db()
            try:
                cur = db.execute(
                    "INSERT INTO ventas (fecha, cliente_id, forma_pago, total) "
                    "VALUES (?, ?, ?, ?)",
                    (request.form["fecha"], request.form.get("cliente_id", type=int),
                     request.form["forma_pago"], total),
                )
                venta_id = cur.lastrowid
                db.executemany(
                    "INSERT INTO detalle_venta (venta_id, tipo_prenda_id, "
                    "subtipo_prenda_id, descripcion, cantidad, precio_unitario) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    [(venta_id, *l) for l in limpias],
                )
                db.commit()
            except Exception:
                db.rollback()
                raise
            flash("Venta registrada.")
            return redirect(url_for("ventas.detalle", venta_id=venta_id))
    return render_template(
        "ventas/form.html", datos=datos, lineas=lineas,
        clientes=clientes_activos(), tipos=tipos_activos(),
        subtipos=[dict(s) for s in subtipos_disponibles()],
        formas_pago=FORMAS_PAGO,
    )


@bp.route("/<int:venta_id>")
@login_required
def detalle(venta_id):
    db = get_db()
    venta = db.execute(
        "SELECT v.*, c.nombre AS cliente FROM ventas v "
        "JOIN clientes c ON c.id = v.cliente_id WHERE v.id = ?", (venta_id,)
    ).fetchone()
    if venta is None:
        abort(404)
    lineas = db.execute(
        """WITH RECURSIVE ruta(id, padre_id, camino) AS (
               SELECT id, padre_id, nombre
               FROM subtipos_prenda WHERE padre_id IS NULL
               UNION ALL
               SELECT s.id, s.padre_id, r.camino || ' › ' || s.nombre
               FROM subtipos_prenda s JOIN ruta r ON s.padre_id = r.id
           )
           SELECT d.*, t.nombre AS tipo, r.camino AS subtipo
           FROM detalle_venta d
           JOIN tipos_prenda t ON t.id = d.tipo_prenda_id
           LEFT JOIN ruta r ON r.id = d.subtipo_prenda_id
           WHERE d.venta_id = ? ORDER BY d.id""", (venta_id,)
    ).fetchall()
    return render_template("ventas/detalle.html", venta=venta, lineas=lineas)


def leer_filtros(args):
    filtros = {
        "desde": args.get("desde", "").strip(),
        "hasta": args.get("hasta", "").strip(),
        "cliente_id": args.get("cliente_id", type=int),
        "forma_pago": args.get("forma_pago", ""),
        "tipo_id": args.get("tipo_id", type=int),
    }
    error = None
    for campo in ("desde", "hasta"):
        if filtros[campo]:
            try:
                date.fromisoformat(filtros[campo])
            except ValueError:
                error = "Una de las fechas no es válida."
                filtros[campo] = ""
    if filtros["desde"] and filtros["hasta"] and filtros["desde"] > filtros["hasta"]:
        error = "La fecha 'desde' no puede ser posterior a 'hasta'."
        filtros["desde"] = filtros["hasta"] = ""
    if filtros["forma_pago"] not in FORMAS_PAGO:
        filtros["forma_pago"] = ""
    return filtros, error


@bp.route("/")
@login_required
def listar():
    filtros, error = leer_filtros(request.args)
    if error:
        flash(error)

    where, params = ["1 = 1"], []
    if filtros["desde"]:
        where.append("v.fecha >= ?")
        params.append(filtros["desde"])
    if filtros["hasta"]:
        where.append("v.fecha <= ?")
        params.append(filtros["hasta"])
    if filtros["cliente_id"]:
        where.append("v.cliente_id = ?")
        params.append(filtros["cliente_id"])
    if filtros["forma_pago"]:
        where.append("v.forma_pago = ?")
        params.append(filtros["forma_pago"])
    if filtros["tipo_id"]:
        where.append("EXISTS (SELECT 1 FROM detalle_venta d "
                     "WHERE d.venta_id = v.id AND d.tipo_prenda_id = ?)")
        params.append(filtros["tipo_id"])
    condicion = " AND ".join(where)

    db = get_db()
    ventas = db.execute(
        f"""SELECT v.id, v.fecha, v.forma_pago, v.total, c.nombre AS cliente,
                   (SELECT COALESCE(SUM(d.cantidad), 0)
                    FROM detalle_venta d WHERE d.venta_id = v.id) AS prendas
            FROM ventas v JOIN clientes c ON c.id = v.cliente_id
            WHERE {condicion}
            ORDER BY v.fecha DESC, v.id DESC""",
        params,
    ).fetchall()
    resumen = db.execute(
        f"SELECT COUNT(*) AS n, COALESCE(SUM(v.total), 0) AS total "
        f"FROM ventas v WHERE {condicion}",
        params,
    ).fetchone()

    return render_template(
        "ventas/listar.html", ventas=ventas, resumen=resumen, filtros=filtros,
        clientes=db.execute("SELECT id, nombre FROM clientes ORDER BY nombre").fetchall(),
        tipos=db.execute("SELECT id, nombre FROM tipos_prenda ORDER BY nombre").fetchall(),
        formas_pago=FORMAS_PAGO,
    )