from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
import pickle
from datetime import datetime, timedelta
import time
import os

app = Flask(__name__)
CORS(app) 

CSV_FILE = "final_crops_weather_dataset_cleaned.csv"
csv_data = None

try:
    if os.path.exists(CSV_FILE):
        csv_data = pd.read_csv(CSV_FILE)
        print(f"[SUCCESS] CSV data loaded successfully: {len(csv_data)} rows")
    else:
        print(f"[WARNING] CSV file not found: {CSV_FILE}")
except Exception as e:
    print(f"[ERROR] Error loading CSV: {e}")
    csv_data = None

class CropYieldNet(nn.Module):
    def __init__(self, input_dim=20, output_dim=11):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 1024),
            nn.BatchNorm1d(1024),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(1024, 768),
            nn.BatchNorm1d(768),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(768, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(),
            nn.Dropout(0.2),
            
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.2),
            
            nn.Linear(256, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(128, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(64, output_dim)
        )
    
    def forward(self, x):
        return self.net(x)
    
    def predict_with_uncertainty(self, x, n_samples=30):

        self.eval()
        predictions = []
        
        for module in self.modules():
            if isinstance(module, nn.Dropout):
                module.train()
        
        for _ in range(n_samples):
            with torch.no_grad():
                pred = self.forward(x)
                predictions.append(pred.numpy())
        
        predictions = np.array(predictions)
        mean_pred = np.mean(predictions, axis=0)
        std_pred = np.std(predictions, axis=0)
        
        for module in self.modules():
            if isinstance(module, nn.Dropout):
                module.eval()
        
        return mean_pred, std_pred

crops = ['wheat', 'maize', 'barley', 'potato', 'sorghum',
         'soybean', 'rice', 'cassava', 'groundnut', 'sugarcane']

model = None
feature_scaler = None
y_scaler = None

try:
    model = CropYieldNet(input_dim=20, output_dim=11)
    if os.path.exists('crop_model.pth'):
        model.load_state_dict(torch.load('crop_model.pth', map_location=torch.device('cpu')))
        model.eval()
        print("[SUCCESS] Model loaded successfully")
    else:
        print("[WARNING] Model file not found: crop_model.pth")
        model = None
    
    if os.path.exists('scalers.pkl'):
        with open('scalers.pkl', 'rb') as f:
            scalers = pickle.load(f)
            feature_scaler = scalers['feature_scaler']
            y_scaler = scalers['y_scaler']
        print("[SUCCESS] Scalers loaded successfully")
    else:
        print("[WARNING] Scalers file not found: scalers.pkl")
        feature_scaler = None
        y_scaler = None
except Exception as e:
    print(f"[ERROR] Error loading model/scalers: {e}")
    model = None
    feature_scaler = None
    y_scaler = None

def fetch_soilgrids_data(lat, lon):
    """Fetch soil data from SoilGrids API"""
    url = f"https://rest.isric.org/soilgrids/v2.0/properties/query?lon={lon}&lat={lat}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return None
        
        data = response.json()
        layers = data.get("properties", {}).get("layers", [])
        results = {}
        
        properties = ["bdod", "cec", "cfvo", "clay", "nitrogen", "phh2o",
                     "sand", "silt", "soc", "wv0033", "ocd", "ocs"]
        
        for layer in layers:
            prop_name = layer.get("name")
            if prop_name in properties:
                depths_data = layer.get("depths", [])
                values_list = []
                for depth in depths_data:
                    val = depth.get("values", {}).get("Q0.5")
                    if val is not None:
                        values_list.append(float(val))
                
                if values_list:
                    results[prop_name] = round(sum(values_list) / len(values_list), 3)
                else:
                    results[prop_name] = None
        
        for prop in properties:
            results.setdefault(prop, None)
        
        return results
    except Exception as e:
        print(f"Error fetching soil data: {e}")
        return None

def fetch_weather_data(lat, lon):
    """Fetch weather data from NASA POWER API"""
    end_date = datetime.today()
    start_date = end_date - timedelta(days=365)
    
    url = (
        f"https://power.larc.nasa.gov/api/temporal/daily/point?"
        f"parameters=T2M,RH2M,PRECTOTCORR,WS2M&community=AG"
        f"&longitude={lon}&latitude={lat}"
        f"&start={start_date.strftime('%Y%m%d')}"
        f"&end={end_date.strftime('%Y%m%d')}"
        f"&format=JSON"
    )
    
    try:
        r = requests.get(url, timeout=15)
        if r.status_code != 200:
            return None
        
        data = r.json()
        properties = data.get("properties", {}).get("parameter", {})
        
        def avg_param(param):
            vals = [v for v in properties.get(param, {}).values() 
                   if v is not None and v != -999]
            return round(sum(vals) / len(vals), 3) if vals else None
        
        return {
            "avg_temp": avg_param("T2M"),
            "humidity": avg_param("RH2M"),
            "rainfall": avg_param("PRECTOTCORR"),
            "windspeed": avg_param("WS2M")
        }
    except Exception as e:
        print(f"Error fetching weather data: {e}")
        return None

def calculate_derived_features(soil_data):
    """Calculate derived soil features"""
    derived = {}
    
    # Sand-silt ratio
    if soil_data.get("sand") and soil_data.get("silt") and soil_data["silt"] != 0:
        derived["sand_silt_ratio"] = round(soil_data["sand"] / soil_data["silt"], 3)
    else:
        derived["sand_silt_ratio"] = None
    
    soc = soil_data.get("soc") or 0
    bdod = soil_data.get("bdod") or 0
    derived["organic_carbon_density"] = round(soc * bdod, 3)
    
    return derived

def find_nearest_csv_location(lat, lon):
    """Find the nearest location in CSV data - ALWAYS returns closest match"""
    if csv_data is None or len(csv_data) == 0:
        return None
    
    csv_data['distance'] = np.sqrt(
        (csv_data['lat'] - lat)**2 + 
        (csv_data['lon'] - lon)**2
    )
    
    nearest_idx = csv_data['distance'].idxmin()
    nearest_row = csv_data.loc[nearest_idx]
    
    distance = nearest_row['distance']
    distance_km = distance * 111
    
    print(f"[INFO] Found nearest CSV location: {distance:.2f}° away (~{distance_km:.0f} km)")
    print(f"   Nearest location coords: lat={nearest_row['lat']:.2f}, lon={nearest_row['lon']:.2f}")
    
    soil_weather_data = {
        'bdod': nearest_row.get('bdod'),
        'cec': nearest_row.get('cec'),
        'cfvo': nearest_row.get('cfvo'),
        'clay': nearest_row.get('clay'),
        'nitrogen': nearest_row.get('nitrogen'),
        'phh2o': nearest_row.get('phh2o'),
        'sand': nearest_row.get('sand'),
        'silt': nearest_row.get('silt'),
        'soc': nearest_row.get('soc'),
        'wv0033': nearest_row.get('wv0033'),
        'ocd': nearest_row.get('ocd'),
        'ocs': nearest_row.get('ocs'),
        'sand_silt_ratio': nearest_row.get('sand_silt_ratio'),
        'organic_carbon_density': nearest_row.get('organic_carbon_density'),
        'avg_temp': nearest_row.get('avg_temp'),
        'humidity': nearest_row.get('humidity'),
        'rainfall': nearest_row.get('rainfall'),
        'windspeed': nearest_row.get('windspeed')
    }
    
    return soil_weather_data

@app.route('/api/analyze', methods=['POST'])
def analyze_location():
    """Main endpoint to analyze a location"""
    try:
        data = request.json
        lat = float(data.get('lat'))
        lon = float(data.get('lon'))
        
        print("\n" + "="*60)
        print(f"[ANALYZING] LOCATION: lat={lat:.4f}, lon={lon:.4f}")
        print("="*60)
        
        data_source = "UNKNOWN"
        soil_data = None
        weather_data = None
        
        print("\n[STEP 1] Attempting to fetch from SoilGrids API...")
        soil_data = fetch_soilgrids_data(lat, lon)
        
        if soil_data and any(v is not None for v in soil_data.values()):
            print("[SUCCESS] Soil data retrieved from SoilGrids API")
            data_source = "SOILGRIDS_API"
            time.sleep(0.5)
            
            print("\n[FETCHING] Weather data from NASA POWER API...")
            weather_data = fetch_weather_data(lat, lon)
            
            if weather_data and any(v is not None for v in weather_data.values()):
                print("[SUCCESS] Weather data retrieved from NASA POWER API")
                data_source = "SOILGRIDS_API + NASA_API"
            else:
                print("[WARNING] NASA POWER API failed, will try CSV fallback")
                soil_data = None 
        else:
            print("[FAILED] SoilGrids API unavailable or returned no data")
        
        if not soil_data:
            print("\n[STEP 2] SoilGrids failed, falling back to CSV for soil data...")
            csv_location_data = find_nearest_csv_location(lat, lon)
            
            if csv_location_data:
                print("[SUCCESS] Using soil data from CSV (nearest neighbor)")
                
                soil_data = {
                    'bdod': csv_location_data.get('bdod'),
                    'cec': csv_location_data.get('cec'),
                    'cfvo': csv_location_data.get('cfvo'),
                    'clay': csv_location_data.get('clay'),
                    'nitrogen': csv_location_data.get('nitrogen'),
                    'phh2o': csv_location_data.get('phh2o'),
                    'sand': csv_location_data.get('sand'),
                    'silt': csv_location_data.get('silt'),
                    'soc': csv_location_data.get('soc'),
                    'wv0033': csv_location_data.get('wv0033'),
                    'ocd': csv_location_data.get('ocd'),
                    'ocs': csv_location_data.get('ocs')
                }
                
                derived = {
                    'sand_silt_ratio': csv_location_data.get('sand_silt_ratio'),
                    'organic_carbon_density': csv_location_data.get('organic_carbon_density')
                }
                
                print("\n[FETCHING] Weather data from NASA POWER API...")
                weather_data = fetch_weather_data(lat, lon)
                
                if weather_data and any(v is not None for v in weather_data.values()):
                    print("[SUCCESS] Weather data retrieved from NASA POWER API")
                    data_source = "CSV_SOIL + NASA_WEATHER"
                else:
                    print("[WARNING] NASA POWER API failed, using weather from CSV")
                    weather_data = {
                        'avg_temp': csv_location_data.get('avg_temp'),
                        'humidity': csv_location_data.get('humidity'),
                        'rainfall': csv_location_data.get('rainfall'),
                        'windspeed': csv_location_data.get('windspeed')
                    }
                    data_source = "CSV_FALLBACK"
            else:
                print("[FAILED] No nearby location found in CSV")
                return jsonify({"error": "Unable to fetch data from APIs or CSV"}), 500
        else:
            derived = calculate_derived_features(soil_data)
        
        print(f"\n[DATA SOURCE] {data_source}")
        print("="*60)
        
        combined_data = {
            "lat": lat,
            "lon": lon,
            **soil_data,
            **weather_data,
            **derived
        }
        
        print("\n[ML MODEL] Running prediction...")
        
        if model is not None and feature_scaler is not None and y_scaler is not None:
            feature_cols = ['lat', 'lon', 'bdod', 'cec', 'cfvo', 'clay', 'nitrogen', 'phh2o',
                           'sand', 'silt', 'soc', 'wv0033', 'ocd', 'ocs',
                           'sand_silt_ratio', 'organic_carbon_density',
                           'avg_temp', 'humidity', 'rainfall', 'windspeed']
            
            features = []
            for col in feature_cols:
                val = combined_data.get(col)
                if val is None or (isinstance(val, float) and np.isnan(val)):
                    val = 0.0 
                features.append(float(val))
            
            features_array = np.array([features], dtype=np.float32)
            
            print(f"[INPUT] Features: {dict(zip(feature_cols, features))}")
            
            features_scaled = feature_scaler.transform(features_array)
            features_tensor = torch.tensor(features_scaled, dtype=torch.float32)
            
            print("[PREDICTION] Running Monte Carlo Dropout for uncertainty estimation...")
            mean_pred_scaled, std_pred_scaled = model.predict_with_uncertainty(features_tensor, n_samples=30)
            
            pred_log = y_scaler.inverse_transform(mean_pred_scaled)
            pred = np.expm1(pred_log) 
            pred = np.clip(pred, 0, None) 
            
            crop_yields = pred[0][:-1] 
            fertility_score = pred[0][-1]  
            crop_uncertainties = std_pred_scaled[0][:-1] 
            
            print(f"\n[RESULTS] PREDICTED CROP YIELDS:")
            for i, crop_name in enumerate(crops):
                print(f"  {crop_name:10s}: {crop_yields[i]:6.2f} tons/ha")
            print(f"\n[RESULTS] PREDICTED FERTILITY SCORE (RAW): {fertility_score:.3f} (0-1 scale)")
            
            top_3_indices = np.argsort(crop_yields)[-3:][::-1]
            
            predicted_crops = []
            for rank, idx in enumerate(top_3_indices):
                crop_name = crops[idx].capitalize()
                yield_val = crop_yields[idx]
                uncertainty = crop_uncertainties[idx]
                
                confidence = max(60, min(95, int(95 - (uncertainty * 15))))
                
                print(f"  {crop_name}: Uncertainty={uncertainty:.3f}, Confidence={confidence}%")
                
                predicted_crops.append({
                    "rank": rank + 1,
                    "name": crop_name,
                    "confidence": confidence,
                    "yieldEstimate": f"{yield_val:.1f}",
                    "yieldUnit": "tons/ha",
                    "waterNeeds": "N/A", 
                    "sunlight": "N/A",
                    "season": "N/A"
                })
            
            print(f"\n[TOP CROPS] Recommendations:")
            for crop in predicted_crops:
                print(f"  {crop['rank']}. {crop['name']}: {crop['yieldEstimate']} {crop['yieldUnit']} (Confidence: {crop['confidence']}%)")
            
        else:
            print("[WARNING] Model not loaded, cannot make predictions")
            return jsonify({"error": "Model not available"}), 500
        
        ph = soil_data.get('phh2o', 70) / 10
        nitrogen_val = soil_data.get('nitrogen', 50) or 50
        soc_val = soil_data.get('soc', 50) or 50
        cec_val = soil_data.get('cec', 60) or 60
        
        fertility_percentage = int(fertility_score * 100)
        
        def get_nutrient_status(value):
            if value >= 80:
                return 'excellent'
            elif value >= 60:
                return 'good'
            elif value >= 40:
                return 'moderate'
            else:
                return 'poor'
        
        soil_fertility = {
            "overallScore": fertility_percentage,
            "ph": round(ph, 1),
            "organicMatter": round((soc_val or 50) / 10, 1),
            "nutrients": [
                {
                    "name": "Nitrogen (N)",
                    "value": int(nitrogen_val),
                    "unit": "kg/ha",
                    "status": get_nutrient_status(nitrogen_val)
                },
                {
                    "name": "Phosphorus (P)",
                    "value": int(soc_val),
                    "unit": "kg/ha",
                    "status": get_nutrient_status(soc_val)
                },
                {
                    "name": "Potassium (K)",
                    "value": int(cec_val),
                    "unit": "kg/ha",
                    "status": get_nutrient_status(cec_val)
                },
                {
                    "name": "Organic Carbon",
                    "value": int(soc_val),
                    "unit": "%",
                    "status": get_nutrient_status(soc_val)
                }
            ]
        }
        
        print(f"\n[SOIL ANALYSIS] Fertility Analysis:")
        print(f"  Overall Score: {fertility_percentage}/100")
        print(f"  pH: {ph:.1f}")
        print(f"  Organic Matter: {soil_fertility['organicMatter']}%")
        for nutrient in soil_fertility['nutrients']:
            print(f"  {nutrient['name']}: {nutrient['value']} {nutrient['unit']} ({nutrient['status']})")
        
        response = {
            "location": {"lat": lat, "lng": lon},
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "crops": predicted_crops,
            "soilFertility": soil_fertility,
            "dataSource": data_source
        }
        
        print(f"\n[COMPLETE] Analysis complete - Data Source: {data_source}")
        print("="*60 + "\n")
        return jsonify(response), 200
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error in analyze_location: {e}")
        print(f"Traceback: {error_trace}")
        return jsonify({"error": str(e), "trace": error_trace}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    print("Starting Flask server...")
    print("Server will run on http://localhost:5000")
    app.run(debug=True, port=5000)
