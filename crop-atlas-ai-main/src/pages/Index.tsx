import { useState, useCallback, lazy, Suspense } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { toast } from 'sonner';
import Header from '@/components/Header';
import ReportPanel from '@/components/ReportPanel';
import CoordinatesDisplay from '@/components/CoordinatesDisplay';
import { analyzeLocation } from '@/lib/api';

// Lazy load the Map component
const Map = lazy(() => import('@/components/Map'));

interface ReportData {
  location: { lat: number; lng: number };
  timestamp: string;
  crops: Array<{
    rank: number;
    name: string;
    confidence: number;
    yieldEstimate: string;
    yieldUnit: string;
    waterNeeds: string;
    sunlight: string;
    season: string;
  }>;
  soilFertility: {
    overallScore: number;
    ph: number;
    organicMatter: number;
    nutrients: Array<{
      name: string;
      value: number;
      unit: string;
      status: 'excellent' | 'good' | 'moderate' | 'poor';
    }>;
  };
}

function MapLoading() {
  return (
    <div className="w-full h-full flex items-center justify-center bg-card rounded-2xl border border-border">
      <div className="text-center">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-muted-foreground">Loading map...</p>
      </div>
    </div>
  );
}

export default function Index() {
  const [selectedLocation, setSelectedLocation] = useState<{ lat: number; lng: number } | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [reportData, setReportData] = useState<ReportData | null>(null);
  const [showReport, setShowReport] = useState(false);

  const handleLocationSelect = useCallback(async (lat: number, lng: number) => {
    setSelectedLocation({ lat, lng });
    setShowReport(true);
    setIsLoading(true);
    setReportData(null);

    try {
      // Call the backend API to analyze the location
      const data = await analyzeLocation(lat, lng);
      setReportData(data);
      
      // Show data source in toast
      const dataSourceMsg = data.dataSource 
        ? `Data source: ${data.dataSource.replace(/_/g, ' ')}`
        : 'Analysis complete!';
      toast.success(dataSourceMsg);
    } catch (error) {
      console.error('Error analyzing location:', error);
      toast.error('Failed to analyze location. Please try again.');
      setShowReport(false);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleRegenerate = useCallback(() => {
    if (selectedLocation) {
      handleLocationSelect(selectedLocation.lat, selectedLocation.lng);
    }
  }, [selectedLocation, handleLocationSelect]);

  const handleCloseReport = useCallback(() => {
    setShowReport(false);
    setSelectedLocation(null);
    setReportData(null);
  }, []);

  return (
    <div className="h-screen bg-background flex flex-col overflow-hidden">
      <Header />
      
      <main className="flex-1 flex flex-col lg:flex-row gap-4 p-4 lg:p-6 overflow-hidden">
        {/* Map Section */}
        <div className={`relative ${showReport ? 'lg:w-1/2' : 'w-full'} flex-1 min-h-0`}>
          <div className="absolute inset-0">
            <Suspense fallback={<MapLoading />}>
              <Map 
                onLocationSelect={handleLocationSelect}
                selectedLocation={selectedLocation}
              />
            </Suspense>
          </div>
          
          {/* Coordinates overlay */}
          <div className="absolute bottom-4 left-4 right-4 lg:right-auto lg:max-w-sm z-30">
            <CoordinatesDisplay 
              lat={selectedLocation?.lat ?? null} 
              lng={selectedLocation?.lng ?? null} 
            />
          </div>
        </div>

        {/* Report Panel */}
        <AnimatePresence mode="wait">
          {showReport && (
            <motion.div
              className="lg:w-1/2 glass-panel p-6 overflow-auto"
              initial={{ opacity: 0, x: 50 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 50 }}
              transition={{ type: 'spring', damping: 25, stiffness: 200 }}
            >
              <ReportPanel
                isLoading={isLoading}
                reportData={reportData}
                onClose={handleCloseReport}
                onRegenerate={handleRegenerate}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      {/* Background gradient effects */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden -z-10">
        <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-primary/5 rounded-full blur-3xl" />
        <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-accent/5 rounded-full blur-3xl" />
      </div>
    </div>
  );
}
