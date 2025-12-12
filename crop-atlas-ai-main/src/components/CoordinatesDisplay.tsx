import { motion, AnimatePresence } from 'framer-motion';
import { Navigation, Copy, Check } from 'lucide-react';
import { useState } from 'react';

interface CoordinatesDisplayProps {
  lat: number | null;
  lng: number | null;
}

export default function CoordinatesDisplay({ lat, lng }: CoordinatesDisplayProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    if (lat && lng) {
      navigator.clipboard.writeText(`${lat.toFixed(6)}, ${lng.toFixed(6)}`);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <AnimatePresence>
      {lat !== null && lng !== null && (
        <motion.div
          className="glass-panel px-4 py-3 flex items-center gap-4"
          initial={{ opacity: 0, scale: 0.9, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.9, y: 20 }}
        >
          <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
            <Navigation className="w-4 h-4 text-primary" />
          </div>
          
          <div className="flex-1">
            <p className="text-xs text-muted-foreground mb-0.5">Selected Coordinates</p>
            <div className="flex items-center gap-3 font-mono text-sm">
              <span className="text-foreground">
                <span className="text-muted-foreground">Lat:</span> {lat.toFixed(6)}°
              </span>
              <span className="text-border">|</span>
              <span className="text-foreground">
                <span className="text-muted-foreground">Lng:</span> {lng.toFixed(6)}°
              </span>
            </div>
          </div>

          <motion.button
            onClick={handleCopy}
            className="w-8 h-8 rounded-lg bg-secondary hover:bg-secondary/80 flex items-center justify-center transition-colors"
            whileTap={{ scale: 0.95 }}
          >
            {copied ? (
              <Check className="w-4 h-4 text-primary" />
            ) : (
              <Copy className="w-4 h-4 text-muted-foreground" />
            )}
          </motion.button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
