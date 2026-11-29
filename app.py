import os
from flask import Flask
import db
import auth

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.path.join(app.instance_path, "locamal.sqlite")
app.config["NOMBRE_NEGOCIO"] = "Loca Mal"
app.config.from_pyfile("config.py")

db.init_app(app)
app.register_blueprint(auth.bp)
app.cli.add_command(auth.crear_admin_command)


@app.route("/")
@auth.login_required
def inicio():
    return "Hola, Loca Mal"