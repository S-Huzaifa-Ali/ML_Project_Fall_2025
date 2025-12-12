import { motion } from 'framer-motion';
import { Cpu, Layers, Leaf, BarChart3 } from 'lucide-react';
import { useEffect, useState } from 'react';

const stages = [
  { icon: Layers, text: 'Analyzing terrain data...', color: 'primary' },
  { icon: Cpu, text: 'Processing soil composition...', color: 'primary' },
  { icon: Leaf, text: 'Evaluating crop suitability...', color: 'primary' },
  { icon: BarChart3, text: 'Calculating yield estimates...', color: 'accent' },
];

export default function LoadingAnalysis() {
  const [currentStage, setCurrentStage] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentStage((prev) => (prev + 1) % stages.length);
    }, 800);
    return () => clearInterval(interval);
  }, []);

  const CurrentIcon = stages[currentStage].icon;

  return (
    <motion.div
      className="glass-panel p-8 flex flex-col items-center justify-center min-h-[400px]"
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
    >
      {/* Animated rings */}
      <div className="relative w-32 h-32 mb-8">
        <motion.div
          className="absolute inset-0 rounded-full border-2 border-primary/30"
          animate={{ scale: [1, 1.2, 1], opacity: [0.3, 0.1, 0.3] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
        <motion.div
          className="absolute inset-2 rounded-full border-2 border-primary/50"
          animate={{ scale: [1, 1.15, 1], opacity: [0.5, 0.2, 0.5] }}
          transition={{ duration: 2, repeat: Infinity, delay: 0.2 }}
        />
        <motion.div
          className="absolute inset-4 rounded-full border-2 border-primary"
          animate={{ rotate: 360 }}
          transition={{ duration: 3, repeat: Infinity, ease: 'linear' }}
        />
        <div className="absolute inset-0 flex items-center justify-center">
          <motion.div
            className="w-16 h-16 rounded-full gradient-primary flex items-center justify-center glow-primary"
            animate={{ scale: [1, 1.1, 1] }}
            transition={{ duration: 1, repeat: Infinity }}
          >
            <CurrentIcon className="w-8 h-8 text-primary-foreground" />
          </motion.div>
        </div>
      </div>

      {/* Stage text */}
      <motion.p
        key={currentStage}
        className="text-lg font-medium text-foreground mb-4"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -10 }}
      >
        {stages[currentStage].text}
      </motion.p>

      {/* Progress dots */}
      <div className="flex gap-2">
        {stages.map((_, idx) => (
          <motion.div
            key={idx}
            className={`w-2 h-2 rounded-full ${idx <= currentStage ? 'bg-primary' : 'bg-muted'}`}
            animate={idx === currentStage ? { scale: [1, 1.3, 1] } : {}}
            transition={{ duration: 0.5 }}
          />
        ))}
      </div>

      {/* Data stream effect */}
      <div className="mt-8 font-mono text-xs text-muted-foreground/50 max-w-xs text-center">
        <motion.span
          animate={{ opacity: [0.3, 1, 0.3] }}
          transition={{ duration: 1, repeat: Infinity }}
        >
          Processing satellite imagery...
        </motion.span>
      </div>
    </motion.div>
  );
}
