import os
from flask import Flask
import db

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.path.join(app.instance_path, "bordados.sqlite")
db.init_app(app)

@app.route("/")
def inicio():
    return "Hola, bordados"