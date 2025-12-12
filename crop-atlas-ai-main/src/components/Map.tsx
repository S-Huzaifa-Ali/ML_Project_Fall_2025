import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import Map from 'ol/Map';
import View from 'ol/View';
import TileLayer from 'ol/layer/Tile';
import XYZ from 'ol/source/XYZ';
import { fromLonLat, toLonLat } from 'ol/proj';
import 'ol/ol.css';

interface MapProps {
  onLocationSelect: (lat: number, lng: number) => void;
  selectedLocation: { lat: number; lng: number } | null;
}

export default function MapComponent({ onLocationSelect, selectedLocation }: MapProps) {
  const mapContainer = useRef<HTMLDivElement>(null);
  const mapRef = useRef<Map | null>(null);
  const markerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!mapContainer.current || mapRef.current) return;

    const map = new Map({
      target: mapContainer.current,
      layers: [
        new TileLayer({
          source: new XYZ({
            url: 'https://{a-c}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png',
            attributions: '© OpenStreetMap © CARTO',
          }),
        }),
      ],
      view: new View({
        center: fromLonLat([0, 20]),
        zoom: 2,
      }),
    });

    map.on('click', (e) => {
      const [lng, lat] = toLonLat(e.coordinate);
      onLocationSelect(lat, lng);
    });

    mapRef.current = map;

    return () => {
      map.setTarget(undefined);
      mapRef.current = null;
    };
  }, [onLocationSelect]);

  useEffect(() => {
    if (!mapRef.current || !selectedLocation) return;

    const view = mapRef.current.getView();
    view.animate({
      center: fromLonLat([selectedLocation.lng, selectedLocation.lat]),
      zoom: 10,
      duration: 1500,
    });

    // Update marker position
    if (markerRef.current && mapContainer.current) {
      const pixel = mapRef.current.getPixelFromCoordinate(
        fromLonLat([selectedLocation.lng, selectedLocation.lat])
      );
      if (pixel) {
        markerRef.current.style.left = `${pixel[0]}px`;
        markerRef.current.style.top = `${pixel[1]}px`;
        markerRef.current.style.display = 'block';
      }
    }
  }, [selectedLocation]);

  return (
    <div className="relative w-full h-full map-container">
      <div className="absolute inset-0 animate-grid pointer-events-none z-10 opacity-30" />
      <div className="absolute top-4 left-4 w-8 h-8 border-l-2 border-t-2 border-primary/50 z-20" />
      <div className="absolute top-4 right-4 w-8 h-8 border-r-2 border-t-2 border-primary/50 z-20" />
      <div className="absolute bottom-4 left-4 w-8 h-8 border-l-2 border-b-2 border-primary/50 z-20" />
      <div className="absolute bottom-4 right-4 w-8 h-8 border-r-2 border-b-2 border-primary/50 z-20" />

      <div ref={mapContainer} className="absolute inset-0 rounded-2xl overflow-hidden" />

      {selectedLocation && (
        <div 
          ref={markerRef}
          className="absolute z-20 pointer-events-none -translate-x-1/2 -translate-y-1/2"
          style={{ left: '50%', top: '50%' }}
        >
          <div className="relative w-10 h-10">
            <div className="absolute inset-0 bg-primary/40 rounded-full animate-ping" />
            <div className="absolute inset-2 bg-gradient-to-br from-primary to-accent rounded-full border-2 border-background shadow-lg shadow-primary/50" />
          </div>
        </div>
      )}

      {!selectedLocation && (
        <motion.div 
          className="absolute bottom-6 left-1/2 -translate-x-1/2 z-20 glass-panel px-6 py-3"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <p className="text-sm text-muted-foreground">
            <span className="text-primary font-medium">Click anywhere</span> on the map to analyze soil & crops
          </p>
        </motion.div>
      )}
    </div>
  );
}
