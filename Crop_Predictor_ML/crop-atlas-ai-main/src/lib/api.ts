// API service for backend communication

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

export interface AnalysisRequest {
  lat: number;
  lon: number;
}

export interface CropPrediction {
  rank: number;
  name: string;
  confidence: number;
  yieldEstimate: string;
  yieldUnit: string;
  waterNeeds: string;
  sunlight: string;
  season: string;
}

export interface SoilFertility {
  overallScore: number;
  ph: number;
  organicMatter: number;
  nutrients: Array<{
    name: string;
    value: number;
    unit: string;
    status: 'excellent' | 'good' | 'moderate' | 'poor';
  }>;
}

export interface AnalysisResponse {
  location: { lat: number; lng: number };
  timestamp: string;
  crops: CropPrediction[];
  soilFertility: SoilFertility;
  dataSource?: string;
}

export async function analyzeLocation(lat: number, lon: number): Promise<AnalysisResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ lat, lon }),
    });

    if (!response.ok) {
      throw new Error(`API request failed: ${response.statusText}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Error calling analysis API:', error);
    throw error;
  }
}

export async function healthCheck(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/health`);
    return response.ok;
  } catch (error) {
    console.error('Health check failed:', error);
    return false;
  }
}
