"""Trip computer: distance, time, average speed and fuel used, from the readings as they arrive. No Kivy, no I/O.

Fuel comes from the engine's fuel rate (PID 015E) when the car reports it. Otherwise it is estimated from air
flow (PID 0110) assuming the engine holds the stoichiometric mixture, which petrol and E85 engines mostly do.
The estimate reads low at full throttle (richer) and high on overrun (fuel cut), and is no use for diesels.
"""

MAX_GAP = 5.0    # seconds: a longer gap means the link dropped, so nothing is assumed about it
# (air to fuel by mass, grams of fuel per litre)
PETROL = (14.7, 745.0)
E85 = (9.8, 781.0)


class TripComputer:
    def __init__(self, fuel=PETROL):
        self.afr, self.density = fuel
        self.reset()

    def reset(self):
        self.seconds = 0.0
        self.distance_km = 0.0
        self.fuel_litres = None      # None until the car has given a fuel figure
        self._fuel_km = 0.0          # distance covered while fuel was being counted
        self._last = None

    def add(self, t, speed_kmh, maf_gps=None, fuel_rate_lph=None):
        """One moment's readings. t is in seconds on any clock that only goes forward."""
        rate = fuel_rate_lph
        if rate is None and maf_gps is not None:
            rate = maf_gps / self.afr / self.density * 3600
        last, self._last = self._last, (t, speed_kmh, rate)
        if last is None:
            return
        dt = t - last[0]
        if not 0 < dt <= MAX_GAP:
            return
        km = (speed_kmh + last[1]) / 2 * dt / 3600
        self.seconds += dt
        self.distance_km += km
        if rate is not None and last[2] is not None:
            self.fuel_litres = (self.fuel_litres or 0.0) + (rate + last[2]) / 2 * dt / 3600
            self._fuel_km += km

    @property
    def average_kmh(self):
        return self.distance_km / self.seconds * 3600 if self.seconds else None

    @property
    def litres_per_100km(self):
        if self.fuel_litres is None or self._fuel_km < 0.1:
            return None
        return self.fuel_litres / self._fuel_km * 100
