import { motion } from 'framer-motion';
import { TrendingUp } from 'lucide-react';

interface CropCardProps {
  rank: number;
  name: string;
  confidence: number;
  yieldEstimate: string;
  yieldUnit: string;
  waterNeeds?: string;
  sunlight?: string;
  season?: string;
  index: number;
}

export default function CropCard({
  rank,
  name,
  confidence,
  yieldEstimate,
  yieldUnit,
  index,
}: CropCardProps) {
  const rankColors = {
    1: 'from-primary to-accent',
    2: 'from-primary/80 to-primary',
    3: 'from-muted-foreground/60 to-muted-foreground/40',
  };

  return (
    <motion.div
      className="glass-panel p-5 relative overflow-hidden group"
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.15 }}
      whileHover={{ scale: 1.02 }}
    >
      {/* Rank badge */}
      <div className={`absolute -top-1 -left-1 w-12 h-12 bg-gradient-to-br ${rankColors[rank as keyof typeof rankColors]} rounded-br-2xl flex items-end justify-end pb-1 pr-2`}>
        <span className="text-primary-foreground font-bold text-lg">#{rank}</span>
      </div>

      {/* Glow on hover */}
      <div className="absolute inset-0 bg-gradient-to-r from-primary/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />

      <div className="ml-10">
        {/* Crop name and confidence */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-semibold text-foreground">{name}</h3>
          <div className="flex items-center gap-2">
            <div className="h-2 w-20 bg-muted rounded-full overflow-hidden">
              <motion.div
                className="h-full gradient-primary"
                initial={{ width: 0 }}
                animate={{ width: `${confidence}%` }}
                transition={{ duration: 1, delay: index * 0.15 + 0.3 }}
              />
            </div>
            <span className="text-sm font-mono text-primary">{confidence}%</span>
          </div>
        </div>

        {/* Yield estimate */}
        <div className="bg-secondary/50 rounded-xl p-4 mb-4">
          <div className="flex items-center gap-2 mb-2">
            <TrendingUp className="w-4 h-4 text-accent" />
            <span className="text-sm text-muted-foreground">Estimated Yield</span>
          </div>
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-bold gradient-text">{yieldEstimate}</span>
            <span className="text-muted-foreground text-sm">{yieldUnit}</span>
          </div>
        </div>

        {/* Note: Water needs, sunlight, and season data removed as they are not predicted by the ML model */}
      </div>
    </motion.div>
  );
}
