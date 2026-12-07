import os
from flask import Flask, render_template
import db
import auth
import clientes
import tipoprenda
import subtipoprenda
import ventas
import reportes
from datetime import date
from db import get_db


app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.path.join(app.instance_path, "locamal.sqlite")
app.config["NOMBRE_NEGOCIO"] = "Loca Mal"
app.config.from_pyfile("config.py")

db.init_app(app)
app.register_blueprint(auth.bp)
app.cli.add_command(auth.crear_admin_command)
app.register_blueprint(clientes.bp)
app.register_blueprint(tipoprenda.bp)
app.register_blueprint(subtipoprenda.bp)
app.register_blueprint(ventas.bp)
app.register_blueprint(reportes.bp)

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")


@app.route("/")
@auth.login_required
def inicio():
    db = get_db()
    hoy = date.today()
    mes_actual = hoy.strftime("%Y-%m")

    mes = db.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS total "
        "FROM ventas WHERE strftime('%Y-%m', fecha) = ?", (mes_actual,)
    ).fetchone()
    prendas = db.execute(
        "SELECT COALESCE(SUM(d.cantidad), 0) AS n "
        "FROM detalle_venta d JOIN ventas v ON v.id = d.venta_id "
        "WHERE strftime('%Y-%m', v.fecha) = ?", (mes_actual,)
    ).fetchone()["n"]
    ultimas = db.execute(
        "SELECT v.id, v.fecha, v.total, c.nombre AS cliente "
        "FROM ventas v JOIN clientes c ON c.id = v.cliente_id "
        "ORDER BY v.fecha DESC, v.id DESC LIMIT 5"
    ).fetchall()

    return render_template("inicio.html", mes=mes, prendas=prendas, ultimas=ultimas,
                           nombre_mes=f"{MESES[hoy.month - 1]} {hoy.year}")