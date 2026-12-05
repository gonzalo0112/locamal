import os
from flask import Flask
import db
import auth
import clientes
import tipoprenda
import subtipoprenda
import ventas
import reportes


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

@app.route("/")
@auth.login_required
def inicio():
    return "Hola, Loca Mal"