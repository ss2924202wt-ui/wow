from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO
import requests
import os

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# ---------------- AI RISK ----------------

def ai_risk(country, proxy, acc, isp):
    score = 70

    if proxy:
        score -= 40
    if acc > 300:
        score -= 15
    if country in ["Unknown", "Russia", "Nigeria"]:
        score -= 10
    if isp and "hosting" in isp.lower():
        score -= 20

    return max(0, min(100, score))


# ---------------- IP GEO ----------------

def get_ip_info(ip):
    try:
        r = requests.get(
            f"http://ip-api.com/json/{ip}?fields=status,country,city,isp,proxy,lat,lon",
            timeout=3
        ).json()

        if r.get("status") == "success":
            return r
    except:
        pass

    return {
        "country": "Unknown",
        "city": "Unknown",
        "isp": "Unknown",
        "proxy": False,
        "lat": None,
        "lon": None
    }


# ---------------- UI ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- SOCKET ----------------

@socketio.on("connect")
def connect():
    print("client connected")


# ---------------- API ----------------

@app.route("/location", methods=["POST"])
def location():
    data = request.json

    ip = request.remote_addr
    acc = float(data.get("acc", 0))
    percent = int(data.get("percent", 0))

    info = get_ip_info(ip)

    country = info["country"]
    city = info["city"]
    isp = info["isp"]
    proxy = info["proxy"]
    lat = info["lat"]
    lon = info["lon"]

    risk = ai_risk(country, proxy, acc, isp)

    payload = {
        "ip": ip,
        "country": country,
        "city": city,
        "isp": isp,
        "lat": lat,
        "lon": lon,
        "risk": risk
    }

    socketio.emit("new_log", payload)

    return jsonify({"ok": True})


# ---------------- RUN ----------------

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))