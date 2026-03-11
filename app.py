from flask import Flask, render_template, request
from decoder import decode_save
import os

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route("/", methods=["GET", "POST"])
def index():

    stats = None

    if request.method == "POST":

        file = request.files["savefile"]
        path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(path)

        data = decode_save(path)

        stats = {
            "zone": data.get("highestFinishedZonePersist", 0),
            "gold": data.get("gold", 0),
            "heroSouls": data.get("heroSouls", 0),
            "ancientSouls": data.get("ancientSoulsTotal", 0),
            "dps": data.get("dps") or data.get("highestDps", 0)
        }

    return render_template("index.html", stats=stats)


if __name__ == "__main__":
    app.run(debug=True)