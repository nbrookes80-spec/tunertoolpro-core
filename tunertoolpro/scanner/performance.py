"""Acceleration timer: 0-60, 0-100 km/h and the quarter mile from the car's speed reading. No Kivy, no I/O.

A run is armed while the car stands still and starts from the last standstill sample. The car reports whole
km/h a few times a second at best, over a slow adapter much less, so treat the times as a guide of a few
tenths, not as timing-strip figures.
"""

QUARTER_MILE_M = 402.336
SPLITS = (60, 100)    # km/h
MAX_GAP = 5.0         # seconds between samples; a longer gap during a run spoils it


class RunTimer:
    def __init__(self):
        self.reset()

    def reset(self):
        self.times = {}        # {'0-60': s, '0-100': s, 'quarter mile': s}
        self.trap_kmh = None   # speed at the end of the quarter mile
        self._last = None
        self._start = None
        self._metres = 0.0

    def add(self, t, speed_kmh):
        last, self._last = self._last, (t, speed_kmh)
        if speed_kmh <= 0:
            if last and last[1] > 0:   # stopped: ready for the next run
                self.reset()
                self._last = (t, speed_kmh)
            return
        if last is None:
            return
        t0, v0 = last
        dt = t - t0
        if v0 <= 0:
            self.times, self.trap_kmh, self._metres = {}, None, 0.0
            self._start = t0
        if self._start is None:
            return
        if not 0 < dt <= MAX_GAP:
            self._start = None
            return
        for split in SPLITS:
            key = f'0-{split}'
            if key not in self.times and v0 < split <= speed_kmh:
                self.times[key] = t0 + dt * (split - v0) / (speed_kmh - v0) - self._start
        metres = (v0 + speed_kmh) / 2 / 3.6 * dt
        if 'quarter mile' not in self.times and self._metres + metres >= QUARTER_MILE_M:
            part = (QUARTER_MILE_M - self._metres) / metres
            self.times['quarter mile'] = t0 + dt * part - self._start
            self.trap_kmh = v0 + (speed_kmh - v0) * part
        self._metres += metres
