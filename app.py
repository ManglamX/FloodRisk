from flask import Flask, request, jsonify, render_template
import pandas as pd
import requests
from datetime import datetime
import csv
import os
from joblib import load
import dotenv
from pymongo import MongoClient

dotenv.load_dotenv()

app = Flask(__name__)

# --- CONFIGURATION & PATHS ---
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH     = os.path.join(BASE_DIR, 'models', 'flood_model.pkl')
WEATHER_PATH   = os.path.join(BASE_DIR, 'models', 'weather_models.pkl')
DATA_PATH      = os.path.join(BASE_DIR, 'Data.csv')

# OpenWeatherMap
WEATHER_API_KEY = os.getenv("API", "ef263587c2d8c3a2c45dcb118076ec9a")
WEATHER_API_URL = "http://api.openweathermap.org/data/2.5/weather"

# MongoDB
MONGO_URI        = os.getenv("MONGO_URI",       "mongodb://localhost:27017")
MONGO_DB         = os.getenv("MONGO_DB",         "flood_db")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "risk_indicators")

# --- MongoDB Connection (lazy – won't crash if Mongo is unavailable) ---
_mongo_client     = None
_mongo_collection = None

def get_mongo_collection():
    """Return the MongoDB collection, connecting lazily on first call."""
    global _mongo_client, _mongo_collection
    if _mongo_collection is not None:
        return _mongo_collection
    try:
        _mongo_client     = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        _mongo_client.admin.command("ping")
        _mongo_collection = _mongo_client[MONGO_DB][MONGO_COLLECTION]
        print("[INFO] MongoDB connected.")
    except Exception as e:
        print(f"[WARN] MongoDB unavailable: {e}. Risk indicators from DB will be skipped.")
        _mongo_collection = None
    return _mongo_collection

# --- MODEL LOADING ---
if not os.path.exists(MODEL_PATH) or not os.path.exists(WEATHER_PATH):
    raise FileNotFoundError(
        f"Model files missing. Checked: {MODEL_PATH} and {WEATHER_PATH}"
    )

flood_model, flood_scaler = load(MODEL_PATH)
temp_model, humidity_model, windspeed_model, rainfall_model = load(WEATHER_PATH)

# --- DATA LOADING ---
def load_data():
    if os.path.exists(DATA_PATH):
        return pd.read_csv(DATA_PATH)
    return pd.DataFrame(columns=['datetime', 'rainfall', 'temp', 'windspeed', 'humidity', 'FLOOD'])

data     = load_data()
features = ['rainfall', 'temp', 'windspeed', 'humidity']

# --- ROUTES ---

@app.route('/')
def home():
    return render_template('index.html')


@app.route("/predict", methods=["POST"])
def predict():
    global data
    try:
        location = request.json.get("location")
        if not location:
            return jsonify({"error": "Location is required"}), 400

        # 1. Fetch current weather from OpenWeatherMap
        weather_response = requests.get(WEATHER_API_URL, params={
            "q":     location,
            "appid": WEATHER_API_KEY,
            "units": "metric"
        })

        if weather_response.status_code != 200:
            return jsonify({"error": "Failed to fetch weather data from API"}), 500

        weather_data    = weather_response.json()
        current_weather = {
            "temp":      weather_data["main"]["temp"],
            "humidity":  weather_data["main"]["humidity"],
            "windspeed": weather_data["wind"]["speed"],
            "rainfall":  weather_data.get("rain", {}).get("1h", 0)
        }

        # 2. Predict flood risk for current weather
        if len(data) >= 5:
            last_5_days = data[features].tail(5)
        else:
            last_5_days = pd.DataFrame([current_weather] * 5)[features]

        current_weather_df = pd.DataFrame([current_weather])
        prediction_input   = pd.concat([last_5_days, current_weather_df], ignore_index=True)
        prediction_input   = prediction_input.tail(6)

        scaled_features       = flood_scaler.transform(prediction_input[features])
        risk_probabilities    = flood_model.predict_proba(scaled_features)
        risk_prediction       = flood_model.predict(scaled_features)[-1]
        risk_percentage       = risk_probabilities[-1][1] * 100

        # 3. Predict next-day weather
        current_weather_values = [current_weather[f] for f in features]
        next_day_temp          = temp_model.predict([current_weather_values])[0]
        next_day_humidity      = humidity_model.predict([current_weather_values])[0]
        next_day_windspeed     = windspeed_model.predict([current_weather_values])[0]
        next_day_rainfall      = rainfall_model.predict([current_weather_values])[0]

        next_day_weather = {
            "temp":      next_day_temp,
            "humidity":  next_day_humidity,
            "windspeed": next_day_windspeed,
            "rainfall":  next_day_rainfall
        }

        # 4. Predict next-day flood risk
        next_day_weather_df         = pd.DataFrame([next_day_weather])
        next_day_scaled             = flood_scaler.transform(next_day_weather_df[features])
        next_day_risk_probabilities = flood_model.predict_proba(next_day_scaled)
        next_day_risk_prediction    = flood_model.predict(next_day_scaled)[0]
        next_day_risk_percentage    = next_day_risk_probabilities[0][1] * 100

        # 5. Save today's data to CSV
        today_date  = datetime.now().strftime("%Y-%m-%d")
        flood_value = 1 if risk_percentage > 75 else 0

        if 'datetime' in data.columns and today_date not in data['datetime'].values:
            new_row = {
                "datetime":  today_date,
                "temp":      current_weather["temp"],
                "humidity":  current_weather["humidity"],
                "windspeed": current_weather["windspeed"],
                "rainfall":  current_weather["rainfall"],
                "FLOOD":     flood_value
            }
            file_exists = os.path.isfile(DATA_PATH)
            with open(DATA_PATH, mode='a', newline='') as file:
                writer = csv.DictWriter(file, fieldnames=new_row.keys())
                if not file_exists:
                    writer.writeheader()
                writer.writerow(new_row)
            data = pd.read_csv(DATA_PATH)

        # 6. Fetch historical risk indicators from MongoDB (Phase 3 output)
        mongo_indicator = None
        try:
            col = get_mongo_collection()
            if col is not None:
                year_month = datetime.now().strftime("%Y-%m")
                doc = col.find_one(
                    {"year_month": year_month},
                    {"_id": 0, "flood_risk_index": 1, "alert_level": 1,
                     "mean_rainfall": 1, "pearson_r_rain_discharge": 1}
                )
                if doc:
                    mongo_indicator = doc
        except Exception:
            pass   # MongoDB errors are non-fatal

        response = {
            "location": location,

            "current_temperature":    round(current_weather["temp"], 2),
            "current_humidity":       round(current_weather["humidity"], 2),
            "current_windspeed":      round(current_weather["windspeed"], 2),
            "current_rainfall":       round(current_weather["rainfall"], 2),
            "current_flood_risk":     "High" if risk_prediction == 1 else "Low",
            "current_risk_percentage": f"{risk_percentage:.2f}%",

            "next_day_temperature":    round(next_day_temp, 2),
            "next_day_humidity":       round(next_day_humidity, 2),
            "next_day_windspeed":      round(next_day_windspeed, 2),
            "next_day_rainfall":       round(next_day_rainfall, 2),
            "next_day_flood_risk":     "High" if next_day_risk_prediction == 1 else "Low",
            "next_day_risk_percentage": f"{next_day_risk_percentage:.2f}%",
        }

        # Attach MongoDB indicators if available
        if mongo_indicator:
            response["historical_risk_index"]         = mongo_indicator.get("flood_risk_index")
            response["historical_alert_level"]        = mongo_indicator.get("alert_level")
            response["historical_avg_rainfall"]       = mongo_indicator.get("mean_rainfall")
            response["historical_rain_discharge_corr"] = mongo_indicator.get("pearson_r_rain_discharge")

        return jsonify(response)

    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500


@app.route("/risk_indicators", methods=["GET"])
def risk_indicators():
    """
    NEW ENDPOINT (Phase 3): Return all monthly flood risk indicators
    stored in MongoDB. Used by the dashboard to display historical analysis.
    Query param: ?limit=12 (default 12 months)
    """
    try:
        col = get_mongo_collection()
        if col is None:
            return jsonify({"error": "MongoDB not available"}), 503

        limit = int(request.args.get("limit", 12))
        docs  = list(col.find(
            {},
            {"_id": 0, "key": 1, "year_month": 1, "flood_risk_index": 1,
             "alert_level": 1, "mean_rainfall": 1, "flood_rate_pct": 1,
             "pearson_r_rain_discharge": 1, "mean_river_discharge": 1}
        ).sort("year_month", -1).limit(limit))

        return jsonify({"indicators": docs, "count": len(docs)})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)