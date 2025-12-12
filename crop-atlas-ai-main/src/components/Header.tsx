import { motion } from 'framer-motion';
import { Sprout, Sparkles } from 'lucide-react';

export default function Header() {
  return (
    <motion.header 
      className="flex items-center justify-between py-4 px-6"
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="flex items-center gap-3">
        <motion.div 
          className="w-10 h-10 rounded-xl gradient-primary flex items-center justify-center glow-primary"
          whileHover={{ scale: 1.05, rotate: 5 }}
        >
          <Sprout className="w-5 h-5 text-primary-foreground" />
        </motion.div>
        <div>
          <h1 className="text-xl font-bold text-foreground flex items-center gap-2">
            AgriVision
            <Sparkles className="w-4 h-4 text-accent" />
          </h1>
          <p className="text-xs text-muted-foreground">AI-Powered Crop Intelligence</p>
        </div>
      </div>
      
      <div className="flex items-center gap-4">
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-secondary/50 border border-border">
          <div className="w-2 h-2 rounded-full bg-primary animate-pulse" />
          <span className="text-xs text-muted-foreground">ML Model Active</span>
        </div>
      </div>
    </motion.header>
  );
}
