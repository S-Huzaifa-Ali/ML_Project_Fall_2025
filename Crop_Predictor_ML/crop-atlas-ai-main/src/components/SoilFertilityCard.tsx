import { motion } from 'framer-motion';
import { Leaf, Droplet, Wind, Flame } from 'lucide-react';

interface NutrientLevel {
  name: string;
  value: number;
  unit: string;
  status: 'excellent' | 'good' | 'moderate' | 'poor';
}

interface SoilFertilityCardProps {
  overallScore: number;
  ph: number;
  organicMatter: number;
  nutrients: NutrientLevel[];
}

const statusColors = {
  excellent: 'bg-soil-excellent',
  good: 'bg-soil-good',
  moderate: 'bg-soil-moderate',
  poor: 'bg-soil-poor',
};

const statusTextColors = {
  excellent: 'text-soil-excellent',
  good: 'text-soil-good',
  moderate: 'text-soil-moderate',
  poor: 'text-soil-poor',
};

export default function SoilFertilityCard({
  overallScore,
  ph,
  organicMatter,
  nutrients,
}: SoilFertilityCardProps) {
  const getScoreLabel = (score: number) => {
    if (score >= 80) return { label: 'Excellent', color: 'text-soil-excellent' };
    if (score >= 60) return { label: 'Good', color: 'text-soil-good' };
    if (score >= 40) return { label: 'Moderate', color: 'text-soil-moderate' };
    return { label: 'Poor', color: 'text-soil-poor' };
  };

  const scoreInfo = getScoreLabel(overallScore);

  return (
    <motion.div
      className="glass-panel p-6"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
    >
      <div className="flex items-center gap-3 mb-6">
        <div className="w-10 h-10 rounded-xl gradient-primary flex items-center justify-center">
          <Leaf className="w-5 h-5 text-primary-foreground" />
        </div>
        <div>
          <h3 className="text-lg font-semibold text-foreground">Soil Fertility Analysis</h3>
          <p className="text-sm text-muted-foreground">Based on regional data</p>
        </div>
      </div>

      {/* Overall Score */}
      <div className="relative mb-8">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-muted-foreground">Overall Fertility Score</span>
          <span className={`font-semibold ${scoreInfo.color}`}>{scoreInfo.label}</span>
        </div>
        <div className="relative h-4 bg-secondary rounded-full overflow-hidden">
          <motion.div
            className="absolute inset-y-0 left-0 gradient-primary rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${overallScore}%` }}
            transition={{ duration: 1.5, ease: 'easeOut' }}
          />
          <div className="absolute inset-0 bg-shimmer-gradient animate-shimmer" style={{ backgroundSize: '200% 100%' }} />
        </div>
        <div className="mt-2 text-right">
          <span className="text-2xl font-bold gradient-text">{overallScore}</span>
          <span className="text-muted-foreground">/100</span>
        </div>
      </div>

      {/* pH and Organic Matter */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-secondary/50 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-2">
            <Droplet className="w-4 h-4 text-blue-400" />
            <span className="text-sm text-muted-foreground">Soil pH</span>
          </div>
          <span className="text-2xl font-bold text-foreground">{ph}</span>
          <span className="text-xs text-muted-foreground ml-1">
            {ph < 6 ? '(Acidic)' : ph > 7.5 ? '(Alkaline)' : '(Neutral)'}
          </span>
        </div>
        <div className="bg-secondary/50 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-2">
            <Wind className="w-4 h-4 text-emerald-400" />
            <span className="text-sm text-muted-foreground">Organic Matter</span>
          </div>
          <span className="text-2xl font-bold text-foreground">{organicMatter}%</span>
        </div>
      </div>

      {/* Nutrient Levels */}
      <div className="space-y-3">
        <p className="text-sm font-medium text-muted-foreground mb-3">Key Nutrients</p>
        {nutrients.map((nutrient, index) => (
          <motion.div
            key={nutrient.name}
            className="flex items-center justify-between"
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 + index * 0.1 }}
          >
            <span className="text-sm text-foreground">{nutrient.name}</span>
            <div className="flex items-center gap-3">
              <div className="w-24 h-2 bg-secondary rounded-full overflow-hidden">
                <motion.div
                  className={`h-full ${statusColors[nutrient.status]}`}
                  initial={{ width: 0 }}
                  animate={{ width: `${Math.min(nutrient.value, 100)}%` }}
                  transition={{ duration: 0.8, delay: 0.6 + index * 0.1 }}
                />
              </div>
              <span className={`text-sm font-mono ${statusTextColors[nutrient.status]}`}>
                {nutrient.value} {nutrient.unit}
              </span>
            </div>
          </motion.div>
        ))}
      </div>
    </motion.div>
  );
}
