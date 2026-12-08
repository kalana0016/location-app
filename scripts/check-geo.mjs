// Self-check for routeOverlap. Run: node scripts/check-geo.mjs
import assert from 'node:assert/strict';
import { routeOverlap } from '../src/lib/geo.ts';

// A 10 km road heading east, as a dense line and as just its two ends.
const point = (latitude, longitude) => ({ latitude, longitude });
const dense = Array.from({ length: 101 }, (_, i) => point(6.9, 79.85 + i * 0.0009));
const sparse = [dense[0], dense[100]];

// Same road reads as full overlap, even when one side has far fewer points.
assert.equal(routeOverlap(dense, dense), 1);
assert.equal(routeOverlap(dense, sparse), 1);
assert.equal(routeOverlap(sparse, dense), 1);

// A parallel road about 550 m north shares nothing.
const parallel = dense.map((p) => point(p.latitude + 0.005, p.longitude));
assert.equal(routeOverlap(parallel, dense), 0);

// Same first half, then it turns north: about half overlaps.
const forked = [...dense.slice(0, 51), ...Array.from({ length: 50 }, (_, i) => point(6.9 + (i + 1) * 0.0009, dense[50].longitude))];
const half = routeOverlap(forked, dense);
assert.ok(half > 0.4 && half < 0.6, `expected about 0.5, got ${half}`);

// Degenerate input never throws.
assert.equal(routeOverlap([], dense), 0);
assert.equal(routeOverlap([dense[0], dense[0]], dense), 0);

console.log('routeOverlap checks passed');
