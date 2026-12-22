
from flask import Flask, render_template, jsonify, request
import requests
import json
import os
from datetime import datetime

app = Flask(__name__)

# ----------------------------------
# LOCATION FILE
# ----------------------------------

LOCATION_FILE = "user_location.txt"


# ----------------------------------
# HOME PAGE
# ----------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# ----------------------------------
# BACKEND HEALTH CHECK
# ----------------------------------

@app.route("/api/health")
def health():
    return jsonify({
        "status": "success",
        "project": "THUNDERGUARD",
        "backend": "connected"
    })


# ----------------------------------
# USER LOCATION API
# ----------------------------------

@app.route("/api/location", methods=["POST"])
def save_location():

    data = request.get_json(silent=True) or {}

    latitude = data.get("latitude")
    longitude = data.get("longitude")

    if latitude is None or longitude is None:
        return jsonify({
            "status": "error",
            "message": "Location coordinates missing"
        }), 400

    try:
        latitude = float(latitude)
        longitude = float(longitude)

        if not (-90 <= latitude <= 90 and
                -180 <= longitude <= 180):
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Invalid location coordinates"
        }), 400

    location_data = {
        "project": "THUNDERGUARD",
        "latitude": latitude,
        "longitude": longitude,
        "saved_at": datetime.now().isoformat()
    }

    try:
        with open(LOCATION_FILE, "w", encoding="utf-8") as file:
            json.dump(location_data, file, indent=4)

        return jsonify({
            "status": "success",
            "message": "Location saved successfully",
            "latitude": latitude,
            "longitude": longitude
        })

    except OSError as error:
        return jsonify({
            "status": "error",
            "message": "Unable to save location",
            "details": str(error)
        }), 500


# ----------------------------------
# VERIFY LOCATION FILE
# ----------------------------------

@app.route("/api/location/verify", methods=["GET"])
def verify_location():

    if not os.path.exists(LOCATION_FILE):
        return jsonify({
            "status": "error",
            "saved": False,
            "message": "Location file not found"
        }), 404

    try:
        with open(LOCATION_FILE, "r", encoding="utf-8") as file:
            location_data = json.load(file)

        return jsonify({
            "status": "success",
            "saved": True,
            "location": location_data
        })

    except (OSError, json.JSONDecodeError) as error:
        return jsonify({
            "status": "error",
            "saved": False,
            "message": str(error)
        }), 500


# ----------------------------------
# LIVE WEATHER MONITORING API
# ----------------------------------

@app.route("/api/weather", methods=["GET"])
def get_weather():

    latitude = request.args.get("latitude")
    longitude = request.args.get("longitude")

    if latitude is None or longitude is None:
        return jsonify({
            "status": "error",
            "message": "Latitude and longitude are required"
        }), 400

    try:
        latitude = float(latitude)
        longitude = float(longitude)

        if not (-90 <= latitude <= 90 and
                -180 <= longitude <= 180):
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Invalid coordinates"
        }), 400

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "precipitation",
            "rain",
            "showers",
            "weather_code",
            "cloud_cover",
            "wind_speed_10m"
        ],
        "hourly": [
            "precipitation_probability",
            "cape"
        ],
        "forecast_days": 1,
        "timezone": "auto"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        weather_data = response.json()

        return jsonify({
            "status": "success",
            "project": "THUNDERGUARD",
            "weather": weather_data
        })

    except requests.RequestException as error:

        return jsonify({
            "status": "error",
            "message": "Weather service unavailable",
            "details": str(error)
        }), 502

    except ValueError:

        return jsonify({
            "status": "error",
            "message": "Unable to process weather data"
        }), 502


# ----------------------------------
# LIGHTNING RISK ASSESSMENT API
# ----------------------------------

@app.route("/api/risk", methods=["POST"])
def assess_lightning_risk():

    data = request.get_json(silent=True) or {}

    try:
        cape = float(data["cape"])
        rain = float(data["rain_probability"])
        clouds = float(data["cloud_cover"])

        if not all(
            map(lambda value: value >= 0,
                [cape, rain, clouds])
        ):
            raise ValueError()

        if rain > 100 or clouds > 100:
            raise ValueError()

    except (KeyError, ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Invalid or missing weather data"
        }), 400

    # Experimental rule-based risk score

    score = 0

    # CAPE assessment
    if cape >= 2500:
        score += 35
    elif cape >= 1500:
        score += 25
    elif cape >= 500:
        score += 15
    elif cape >= 100:
        score += 5

    # Rain probability assessment
    if rain >= 70:
        score += 25
    elif rain >= 40:
        score += 15
    elif rain >= 20:
        score += 8

    # Cloud cover assessment
    if clouds >= 90:
        score += 20
    elif clouds >= 75:
        score += 12
    elif clouds >= 60:
        score += 5

    score = min(score, 100)

    # Determine risk level
    if score >= 65:
        level = "Severe"
    elif score >= 45:
        level = "High"
    elif score >= 25:
        level = "Moderate"
    else:
        level = "Low"

    return jsonify({
        "status": "success",
        "project": "THUNDERGUARD",
        "risk_level": level,
        "risk_score": score,
        "message": "Experimental weather-based risk assessment"
    })


# ----------------------------------
# RUN FLASK SERVER
# ----------------------------------

if __name__ == "__main__":
    app.run(debug=True)
