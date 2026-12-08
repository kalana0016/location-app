import type { LatLng } from './directions';

const EARTH_RADIUS_METERS = 6371000;

export function haversineMeters(a: LatLng, b: LatLng): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(b.latitude - a.latitude);
  const dLng = toRad(b.longitude - a.longitude);
  const lat1 = toRad(a.latitude);
  const lat2 = toRad(b.latitude);

  const sinDLat = Math.sin(dLat / 2);
  const sinDLng = Math.sin(dLng / 2);
  const h = sinDLat * sinDLat + Math.cos(lat1) * Math.cos(lat2) * sinDLng * sinDLng;
  return 2 * EARTH_RADIUS_METERS * Math.asin(Math.min(1, Math.sqrt(h)));
}

const METERS_PER_DEGREE = 111320;

/** Distance from `point` to the segment a–b. Flat-earth maths, which is accurate enough at street scale. */
function metersToSegment(point: LatLng, a: LatLng, b: LatLng): number {
  const metersPerDegreeLng = METERS_PER_DEGREE * Math.cos((point.latitude * Math.PI) / 180);
  const ax = (a.longitude - point.longitude) * metersPerDegreeLng;
  const ay = (a.latitude - point.latitude) * METERS_PER_DEGREE;
  const dx = (b.longitude - a.longitude) * metersPerDegreeLng;
  const dy = (b.latitude - a.latitude) * METERS_PER_DEGREE;
  const lengthSquared = dx * dx + dy * dy;
  const t = lengthSquared === 0 ? 0 : Math.max(0, Math.min(1, -(ax * dx + ay * dy) / lengthSquared));
  return Math.hypot(ax + t * dx, ay + t * dy);
}

/**
 * How much of `path` runs along `other`, from 0 (different roads) to 1 (same
 * road). Checks points spread evenly by distance along `path`, so a long
 * straight highway counts as much as a twisty city street of the same length.
 */
export function routeOverlap(path: LatLng[], other: LatLng[], toleranceMeters = 40, samples = 24): number {
  if (path.length < 2 || other.length < 2) return 0;

  const distanceAt = [0];
  for (let i = 1; i < path.length; i++) {
    distanceAt.push(distanceAt[i - 1] + haversineMeters(path[i - 1], path[i]));
  }
  const total = distanceAt[distanceAt.length - 1];
  if (total === 0) return 0;

  let near = 0;
  let index = 0;
  for (let sample = 0; sample < samples; sample++) {
    // Bucket midpoints: skips the shared start and end that every option has.
    const target = (total * (sample + 0.5)) / samples;
    while (index < path.length - 2 && distanceAt[index + 1] < target) index++;

    const segmentLength = distanceAt[index + 1] - distanceAt[index];
    const fraction = segmentLength === 0 ? 0 : (target - distanceAt[index]) / segmentLength;
    const point = {
      latitude: path[index].latitude + (path[index + 1].latitude - path[index].latitude) * fraction,
      longitude: path[index].longitude + (path[index + 1].longitude - path[index].longitude) * fraction,
    };

    for (let j = 1; j < other.length; j++) {
      if (metersToSegment(point, other[j - 1], other[j]) <= toleranceMeters) {
        near++;
        break;
      }
    }
  }

  return near / samples;
}
