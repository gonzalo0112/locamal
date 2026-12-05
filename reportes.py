from datetime import date

from flask import Blueprint, flash, render_template, request

from auth import login_required
from db import get_db

bp = Blueprint("reportes", __name__, url_prefix="/reportes")


def leer_periodo(args):
    periodo = {"desde": args.get("desde", "").strip(),
               "hasta": args.get("hasta", "").strip()}
    error = None
    for campo in ("desde", "hasta"):
        if periodo[campo]:
            try:
                date.fromisoformat(periodo[campo])
            except ValueError:
                error = "Una de las fechas no es válida."
                periodo[campo] = ""
    if periodo["desde"] and periodo["hasta"] and periodo["desde"] > periodo["hasta"]:
        error = "La fecha 'desde' no puede ser posterior a 'hasta'."
        periodo["desde"] = periodo["hasta"] = ""
    return periodo, error


def condicion_periodo(periodo):
    where, params = ["1 = 1"], []
    if periodo["desde"]:
        where.append("v.fecha >= ?")
        params.append(periodo["desde"])
    if periodo["hasta"]:
        where.append("v.fecha <= ?")
        params.append(periodo["hasta"])
    return " AND ".join(where), params


@bp.route("/")
@login_required
def index():
    periodo, error = leer_periodo(request.args)
    if error:
        flash(error)
    condicion, params = condicion_periodo(periodo)
    db = get_db()

    por_tipo = db.execute(
        f"""SELECT t.nombre AS tipo,
                   SUM(d.cantidad) AS cantidad,
                   SUM(d.cantidad * d.precio_unitario) AS monto
            FROM detalle_venta d
            JOIN ventas v ON v.id = d.venta_id
            JOIN tipos_prenda t ON t.id = d.tipo_prenda_id
            WHERE {condicion}
            GROUP BY t.id, t.nombre
            ORDER BY cantidad DESC, t.nombre""",
        params,
    ).fetchall()

    por_mes = db.execute(
        f"""SELECT strftime('%Y-%m', v.fecha) AS mes,
                   COUNT(*) AS ventas,
                   SUM(v.total) AS total
            FROM ventas v
            WHERE {condicion}
            GROUP BY mes
            ORDER BY mes DESC""",
        params,
    ).fetchall()

    total_prendas = sum(f["cantidad"] for f in por_tipo)
    total_facturado = sum(f["total"] for f in por_mes)
    mas_vendidos = ([f["tipo"] for f in por_tipo
                     if f["cantidad"] == por_tipo[0]["cantidad"]]
                    if por_tipo else [])

    hoy = date.today()
    atajos = {
        "Este mes": hoy.replace(day=1).isoformat(),
        "Este año": hoy.replace(month=1, day=1).isoformat(),
    }
    return render_template("reportes/index.html", periodo=periodo, por_tipo=por_tipo,
                           por_mes=por_mes, total_prendas=total_prendas,
                           total_facturado=total_facturado,
                           mas_vendidos=mas_vendidos, atajos=atajos,
                           hoy=hoy.isoformat())