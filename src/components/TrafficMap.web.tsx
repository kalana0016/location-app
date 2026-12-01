// Web fallback for TrafficMap.
//
// `react-native-maps` only supports iOS/Android and imports react-native
// internals that don't exist on web, so Metro would fail to bundle it. Metro
// picks this `.web.tsx` file over `TrafficMap.tsx` when building for web, which
// keeps `react-native-maps` out of the web bundle entirely.
//
// This is a lightweight placeholder with the same props as the native map. To
// get a real map on web, swap the body for a Google Maps JS / Leaflet component.

import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { LatLng, RouteOption } from '../lib/directions';
import { IncidentReport } from '../lib/supabase';
import { colors } from '../theme/colors';

interface Props {
  userLocation: LatLng | null;
  heading?: number | null;
  originCoords?: LatLng | null;
  destCoords?: LatLng | null;
  activeRoute?: RouteOption | null;
  alternativeRoutes?: RouteOption[];
  onSelectAlternative?: (route: RouteOption) => void;
  incidents?: IncidentReport[];
  followUser?: boolean;
}

const fmt = (p: LatLng) => `${p.latitude.toFixed(5)}, ${p.longitude.toFixed(5)}`;

export default function TrafficMap({
  userLocation,
  originCoords,
  destCoords,
  activeRoute,
  alternativeRoutes,
  onSelectAlternative,
  incidents,
}: Props) {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>Map preview unavailable on web</Text>
      <Text style={styles.subtitle}>Open the app on iOS or Android to see the live traffic map.</Text>

      <View style={styles.card}>
        {userLocation && <Text style={styles.row}>You: {fmt(userLocation)}</Text>}
        {originCoords && <Text style={styles.row}>From: {fmt(originCoords)}</Text>}
        {destCoords && <Text style={styles.row}>To: {fmt(destCoords)}</Text>}
        {activeRoute && (
          <Text style={styles.row}>
            Route: {activeRoute.summary} · {activeRoute.distanceText} ·{' '}
            {activeRoute.durationInTrafficText}
          </Text>
        )}
        {!!incidents?.length && <Text style={styles.row}>Incidents nearby: {incidents.length}</Text>}
      </View>

      {!!alternativeRoutes?.length && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Alternative routes</Text>
          {alternativeRoutes.map((route) => (
            <Text
              key={route.routeKey}
              style={[styles.row, styles.link]}
              onPress={() => onSelectAlternative?.(route)}
            >
              {route.summary} · {route.distanceText} · {route.durationInTrafficText}
            </Text>
          ))}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    gap: 12,
  },
  title: { fontSize: 18, fontWeight: '600', color: colors.textPrimary },
  subtitle: { fontSize: 14, color: colors.textSecondary, textAlign: 'center' },
  card: {
    backgroundColor: colors.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 12,
    gap: 4,
    maxWidth: 480,
    width: '100%',
  },
  cardTitle: { fontSize: 14, fontWeight: '600', color: colors.textPrimary },
  row: { fontSize: 13, color: colors.textPrimary },
  link: { color: colors.primary },
});
