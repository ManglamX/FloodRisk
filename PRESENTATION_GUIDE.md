# 🎓 Professor Presentation & Setup Guide

This document is your "cheat sheet" designed specifically for when you need to present your Big Data project to your professor.

---

## 🚀 Part 1: How to Start the Project (Before the Professor Looks)

Before the presentation begins, make sure everything is running smoothly in the background.

**Step 1: Start the Web App (Windows)**
1. Open PowerShell or Command Prompt.
2. Navigate to the project folder: `cd C:\Users\Manglam\Documents\Flood_Prediction_App`
3. Activate your Python environment (if you are using one).
4. Run the Flask application:
   ```bash
   python app.py
   ```
5. Leave this terminal open.

**Step 2: Log into your Database (Browser)**
1. Open your browser and go to MongoDB Atlas.
2. Log in and open the "Collections" view so you are ready to show the professor the `risk_indicators` collection inside `flood_db` if they ask "where is the data stored?"

**Step 3: Keep the Webpage Ready (Browser)**
1. Open a new tab and go to `http://127.0.0.1:5000`
2. Make sure the dark theme interface loads.

---

## 🗣️ Part 2: How to Present the Project (The Script)

When the professor asks you to demonstrate your project, follow this exact flow to highlight the **Big Data Analytics** requirements.

### 1. The Introduction (The "Why")
> *"Hello sir/ma'am. My project is a **Flood Risk Prediction System powered by Big Data Analytics**. Traditional flood systems only look at current weather. My system processes massive amounts of historical weather and river data utilizing the **Hadoop MapReduce framework**, stores the insights in a **MongoDB Cloud Database**, and combines it with **Real-Time API data** to predict immediate flood risk."*

### 2. Show the Web Interface (The "What")
1. Go to your browser (`http://127.0.0.1:5000`).
2. Type in a city like **"Mumbai"** and click **Predict Risk**.
> *"Here in the web interface, I can input any city. The system makes a live API call to OpenWeatherMap to get the current temperature, humidity, and rainfall. It then passes this through a trained Machine Learning model to calculate the immediate risk probability."*
3. Point out the "Current Day" and "Next Day Forecast" boxes.

### 3. Show the Big Data / MapReduce Element (The "How" - MOST IMPORTANT)
1. **Scroll down to the "Monthly Flood Risk Indicators" table.**
> *"While the live API provides current risk, the historical intelligence comes from Hadoop. I wrote a Python MapReduce job that processes raw, daily datasets containing millions of datapoints about rainfall, soil saturation, and river discharge."*
2. **Explain the Mapping and Reducing:**
> *"The **Mapper** extracts the relevant features and groups the data by year and month. 
> The **Reducer** then aggregates this data. But it doesn't just average the numbers—it calculates the **Pearson Correlation Coefficient** between rainfall intensity and river discharge to find patterns, ultimately outputting a single Risk Index out of 100."*

### 4. Show the Cloud Integration (MongoDB)
> *"Since Big Data systems are distributed, the raw MapReduce output file isn't suitable for real-time web querying. So, my pipeline automatically bulk uploads the `part-00000` output directly into **MongoDB Atlas in the cloud**."*
*If they are interested, switch tabs to your MongoDB Atlas dashboard and show them the JSON documents!*

---

## 🛠️ Part 3: What if the Professor Asks to see Hadoop running?

If your professor says, *"Can you actually show me the MapReduce job running in Hadoop?"*

**Don't panic! You have Ubuntu WSL completely set up.**

1. Open a new PowerShell window.
2. Type `ubuntu` to enter your Linux sub-system.
3. Start Hadoop (if it isn't already running):
   ```bash
   start-dfs.sh
   start-yarn.sh
   ```
4. Delete the old output (so Hadoop doesn't crash):
   ```bash
   hdfs dfs -rm -r -f /flood_project/processed_indicators
   ```
5. Run the job live in front of them:
   ```bash
   cd ~/flood_hadoop/mapreduce
   hadoop jar ~/hadoop/share/hadoop/tools/lib/hadoop-streaming-*.jar \
     -mapper mapper.py \
     -reducer reducer.py \
     -input /flood_project/raw_data/extended_flood_data.csv \
     -output /flood_project/processed_indicators \
     -file mapper.py \
     -file reducer.py
   ```
6. As the Map 100% / Reduce 100% logs scroll down the screen, explain: *"As you can see, the YARN resource manager is coordinating the Map and Reduce tasks here locally."*

### You are completely prepared. Good luck! 🎯

---

## 🛑 Part 4: How to Stop Hadoop (After Presentation)

To free up memory on your computer after the presentation, you should safely stop the Hadoop cluster:

1. Inside your `ubuntu` terminal, run:
   ```bash
   stop-yarn.sh
   stop-dfs.sh
   ```
2. Type `exit` to close the Ubuntu terminal.
3. If you want to shut down WSL entirely to free up RAM, open Windows PowerShell and run:
   ```bash
   wsl --shutdown
   ```
