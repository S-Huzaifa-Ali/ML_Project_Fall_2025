// Mock data generator for demonstration
// In production, this would be replaced by your ML model API

const cropDatabase = [
  { name: 'Rice', yieldRange: [2.5, 4.5], unit: 'tons/ha', waterNeeds: 'High', sunlight: 'Full', season: 'Kharif' },
  { name: 'Wheat', yieldRange: [2.8, 4.2], unit: 'tons/ha', waterNeeds: 'Medium', sunlight: 'Full', season: 'Rabi' },
  { name: 'Maize', yieldRange: [3.0, 5.5], unit: 'tons/ha', waterNeeds: 'Medium', sunlight: 'Full', season: 'Kharif' },
  { name: 'Cotton', yieldRange: [1.5, 2.8], unit: 'tons/ha', waterNeeds: 'Medium', sunlight: 'Full', season: 'Kharif' },
  { name: 'Sugarcane', yieldRange: [60, 100], unit: 'tons/ha', waterNeeds: 'High', sunlight: 'Full', season: 'Annual' },
  { name: 'Soybean', yieldRange: [1.8, 3.2], unit: 'tons/ha', waterNeeds: 'Medium', sunlight: 'Full', season: 'Kharif' },
  { name: 'Groundnut', yieldRange: [1.2, 2.5], unit: 'tons/ha', waterNeeds: 'Low', sunlight: 'Full', season: 'Kharif' },
  { name: 'Potato', yieldRange: [15, 25], unit: 'tons/ha', waterNeeds: 'Medium', sunlight: 'Partial', season: 'Rabi' },
  { name: 'Tomato', yieldRange: [20, 40], unit: 'tons/ha', waterNeeds: 'Medium', sunlight: 'Full', season: 'Year-round' },
  { name: 'Onion', yieldRange: [12, 22], unit: 'tons/ha', waterNeeds: 'Low', sunlight: 'Full', season: 'Rabi' },
  { name: 'Chickpea', yieldRange: [0.8, 1.8], unit: 'tons/ha', waterNeeds: 'Low', sunlight: 'Full', season: 'Rabi' },
  { name: 'Mustard', yieldRange: [1.0, 2.0], unit: 'tons/ha', waterNeeds: 'Low', sunlight: 'Full', season: 'Rabi' },
];

function getRandomFromRange(min: number, max: number): number {
  return Math.random() * (max - min) + min;
}

function shuffleArray<T>(array: T[]): T[] {
  const shuffled = [...array];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }
  return shuffled;
}

export function generateMockReport(lat: number, lng: number) {
  // Simulate some variation based on coordinates
  const latFactor = Math.abs(lat) / 90;
  const lngFactor = (lng + 180) / 360;
  
  // Select 3 random crops
  const selectedCrops = shuffleArray(cropDatabase).slice(0, 3);
  
  const crops = selectedCrops.map((crop, index) => {
    const confidence = Math.round(95 - index * 8 - Math.random() * 5);
    const yieldValue = getRandomFromRange(crop.yieldRange[0], crop.yieldRange[1]);
    
    return {
      rank: index + 1,
      name: crop.name,
      confidence,
      yieldEstimate: yieldValue.toFixed(1),
      yieldUnit: crop.unit,
      waterNeeds: crop.waterNeeds,
      sunlight: crop.sunlight,
      season: crop.season,
    };
  });

  // Generate soil fertility data
  const overallScore = Math.round(50 + latFactor * 30 + Math.random() * 20);
  const ph = Number((5.5 + Math.random() * 2.5).toFixed(1));
  const organicMatter = Number((1.5 + Math.random() * 3).toFixed(1));

  const getNutrientStatus = (value: number): 'excellent' | 'good' | 'moderate' | 'poor' => {
    if (value >= 80) return 'excellent';
    if (value >= 60) return 'good';
    if (value >= 40) return 'moderate';
    return 'poor';
  };

  const nutrients = [
    { name: 'Nitrogen (N)', value: Math.round(40 + Math.random() * 50), unit: 'kg/ha' },
    { name: 'Phosphorus (P)', value: Math.round(30 + Math.random() * 50), unit: 'kg/ha' },
    { name: 'Potassium (K)', value: Math.round(50 + Math.random() * 45), unit: 'kg/ha' },
    { name: 'Organic Carbon', value: Math.round(35 + Math.random() * 55), unit: '%' },
  ].map(n => ({
    ...n,
    status: getNutrientStatus(n.value),
  }));

  return {
    location: { lat, lng },
    timestamp: new Date().toLocaleString(),
    crops,
    soilFertility: {
      overallScore,
      ph,
      organicMatter,
      nutrients,
    },
  };
}
