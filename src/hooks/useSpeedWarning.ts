import { useEffect, useRef, useState } from 'react';
import { Vibration } from 'react-native';

export const SPEED_LIMIT_KMH = 45;
// Hysteresis: the warning clears only once speed drops a bit below the limit,
// so GPS jitter around 45 km/h doesn't make the alert flicker.
const CLEAR_MARGIN_KMH = 3;
const SNOOZE_MS = 60 * 1000; // after dismissing, stay quiet for a minute.

interface SpeedWarning {
  overLimit: boolean;
  currentKmh: number;
  acknowledge: () => void;
}

export function useSpeedWarning(speedMetersPerSecond: number | null): SpeedWarning {
  const currentKmh = Math.round((speedMetersPerSecond ?? 0) * 3.6);
  const [overLimit, setOverLimit] = useState(false);
  const snoozeUntilRef = useRef(0);

  useEffect(() => {
    if (currentKmh > SPEED_LIMIT_KMH) {
      if (!overLimit && Date.now() > snoozeUntilRef.current) {
        setOverLimit(true);
        Vibration.vibrate([0, 400, 200, 400]);
      }
    } else if (currentKmh <= SPEED_LIMIT_KMH - CLEAR_MARGIN_KMH && overLimit) {
      setOverLimit(false);
    }
  }, [currentKmh, overLimit]);

  const acknowledge = () => {
    snoozeUntilRef.current = Date.now() + SNOOZE_MS;
    setOverLimit(false);
  };

  return { overLimit, currentKmh, acknowledge };
}
