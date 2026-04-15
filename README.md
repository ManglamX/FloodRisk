# 🌊 Flood Risk Prediction System — Big Data Analytics
![Logo](./logo.png)

<div align="center">

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![Flask](https://img.shields.io/badge/Flask-2.0%2B-green?style=for-the-badge&logo=flask)
![Hadoop](https://img.shields.io/badge/Hadoop-MapReduce-yellow?style=for-the-badge&logo=apachehadoop)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?style=for-the-badge&logo=mongodb)
![Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge)

</div>

## 📖 Overview

The **Flood Risk Prediction System — Big Data Analytics** is a full-stack machine learning application designed to predict the likelihood of flooding and compute historical risk indicators using distributed big data processing.

By integrating live meteorological data from the **OpenWeatherMap API**, local machine learning models, and a **Hadoop MapReduce pipeline**, the system provides both real-time immediate predictions and deep historical analysis of flood risks, stored securely in **MongoDB Atlas** in the cloud.

## ✨ Key Features

* **Real-Time Data Integration:** Fetches live temperature, humidity, wind speed, and rainfall data via the OpenWeatherMap API for the specified city.
* **Dual-Layer Real-Time Prediction:**
    * **Current Risk:** Evaluates immediate flood threats using random forest / logistic regression based on live conditions.
    * **Future Forecasting:** Uses predictive models to estimate next-day weather and subsequent flood risk.
* **Big Data Pipeline (Hadoop MapReduce):**
    * Uses Hadoop Streaming (Python) to process raw historical datasets.
    * Computes monthly averages, flood occurrence rates, and **Pearson correlations** between rainfall intensity and river discharge.
    * Synthesizes complex indicators like `soil_saturation` and `river_level`.
* **Cloud Storage (MongoDB Atlas):** Processed MapReduce indicators are bulk-upserted into a MongoDB cloud cluster for real-time retrieval by the web application.
* **Interactive UI:** A dark, glassmorphism-themed web interface displaying both real-time predictions and historical MongoDB indicators.

## 🛠️ Tech Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Backend API** | Python, Flask | RESTful API and server-side logic coordinating predictions and DB access. |
| **Big Data Processing**| Hadoop, MapReduce | Distributed processing of large-scale historical flood data. |
| **Database** | MongoDB Atlas | Cloud NoSQL database storing monthly summarized risk indicators. |
| **ML Engine** | Scikit-Learn | Models for realtime risk classification and regression. |
| **External API** | OpenWeatherMap | Source for real-time municipal meteorological data. |

## 📂 Project Structure

```bash
/
├── hadoop/
│   ├── data_ingestion/       # Scripts to generate/simulate massive datasets (HDFS ready)
│   ├── mapreduce/            # Python Mapper and Reducer scripts for Hadoop Streaming
│   └── mongodb/              # Scripts to bulk-import MapReduce results to MongoDB Atlas
├── models/
│   ├── flood_model.pkl       # Trained classifier for flood risk
│   └── weather_models.pkl    # Regression models for next-day weather prediction
├── templates/
│   └── index.html            # Frontend user interface (Glassmorphism design)
├── app.py                    # Main Flask application entry point
├── run_pipeline.py           # Single-click local runner for the entire Big Data pipeline
├── Data.csv                  # Raw dataset
├── .env                      # Environment variables (MongoDB URI, API Keys)
└── requirements.txt          # Python dependencies
```

## 🚀 Getting Started

Follow these steps to set up the project locally.

#### Prerequisites
- Python 3.8 or higher
- An API Key from OpenWeatherMap
- A MongoDB Atlas Cluster (Free tier works perfectly)

#### 1. Installation
Clone the repository and install dependencies:

```Bash
git clone https://github.com/your-username/flood-prediction-app.git
cd flood-prediction-app

# Create a virtual environment
python -m venv venv
# Windows: venv\Scripts\activate | Mac/Linux: source venv/bin/activate

pip install -r requirement.txt
```

#### 2. Configuration
Create a `.env` file in the root directory and add your keys:

```ini
# OpenWeatherMap Key
API=your_openweathermap_api_key_here

# MongoDB Atlas Connection
MONGO_URI=mongodb+srv://<username>:<password>@<cluster-url>/?retryWrites=true&w=majority
MONGO_DB=flood_db
MONGO_COLLECTION=risk_indicators
```

#### 3. Run the Big Data Pipeline
You have two options for processing the analytical data into MongoDB:

**Option A (Simplified Python Simulation):**
Run the local pipeline which simulates MapReduce logic without requiring a cluster:
```Bash
python run_pipeline.py
```

**Option B (True Hadoop MapReduce via WSL):**
If you have a Linux/WSL environment with Hadoop installed:
1. Start your Hadoop cluster: `start-dfs.sh` and `start-yarn.sh`
2. Run the Hadoop Streaming job:
```Bash
cd hadoop/mapreduce
hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
  -mapper mapper.py \
  -reducer reducer.py \
  -input /flood_project/raw_data/extended_flood_data.csv \
  -output /flood_project/processed_indicators \
  -file mapper.py \
  -file reducer.py
```

#### 4. Run the Web Application

```Bash
python app.py
```
Access the application by navigating to: `http://127.0.0.1:5000`

## 🧠 Hadoop MapReduce Pipeline
The project utilizes a standard Map-Sort-Reduce architecture:
1. **Mapper (`mapper.py`)**: Reads raw CSV data row by row, extracts numeric features, and emits key-value pairs where the key is the `Location_Year-Month`.
2. **Reducer (`reducer.py`)**: Aggregates records grouped by month, calculating average rainfall, soil saturation, and the Pearson correlation between rainfall and river discharge, ultimately producing a composite `flood_risk_index (0-100)`.

## 🤝 Contributing
Contributions are welcome! Please follow these steps:

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.
