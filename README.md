# 🌤️ SkyScope — Real-Time Weather App

A beautifully designed Streamlit weather app powered by OpenWeatherMap.

## Features
- 🔍 Search any city worldwide
- 🌡️ Current temp, feels-like, humidity, wind, pressure, visibility
- 🌅 Sunrise / sunset times
- 📅 5-day daily forecast cards
- 📈 Temperature & humidity trend chart (Plotly)
- 🌦️ Dynamic weather icons
- 🔄 °C / °F toggle
- 💻 Demo mode (no API key needed to preview)

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Get a free API key
Sign up at https://openweathermap.org/api (free tier is sufficient).

### 3. Add your API key
Open `weather_app.py` and replace line:
```python
API_KEY = "demo"
```
with:
```python
API_KEY = "your_actual_api_key_here"
```

### 4. Run the app
```bash
streamlit run weather_app.py
```

## Sample Queries
Try these cities when the app opens:
- London
- Tokyo
- New York
- Sydney
- Paris
- Dubai
- Mumbai
- Toronto

## Project Structure
```
weather_app.py      ← Main Streamlit application
requirements.txt    ← Python dependencies
README.md           ← This file
```
