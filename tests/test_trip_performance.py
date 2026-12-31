"""Trip computer and acceleration timer."""

import unittest

from tunertoolpro.scanner.performance import QUARTER_MILE_M, RunTimer
from tunertoolpro.scanner.trip import TripComputer


class TripTests(unittest.TestCase):
    def test_distance_time_and_average_speed(self):
        trip = TripComputer()
        for t in range(0, 61):
            trip.add(t, 60)
        self.assertAlmostEqual(trip.distance_km, 1.0)
        self.assertAlmostEqual(trip.seconds, 60)
        self.assertAlmostEqual(trip.average_kmh, 60)

    def test_fuel_from_the_engines_fuel_rate(self):
        trip = TripComputer()
        for t in range(0, 3601, 2):
            trip.add(t, 100, fuel_rate_lph=8.0)
        self.assertAlmostEqual(trip.fuel_litres, 8.0)
        self.assertAlmostEqual(trip.litres_per_100km, 8.0)

    def test_fuel_from_air_flow(self):
        trip = TripComputer()
        for t in range(0, 101):
            trip.add(t, 0, maf_gps=14.7)          # 1 g of petrol a second
        self.assertAlmostEqual(trip.fuel_litres, 100 / 745)
        self.assertIsNone(trip.litres_per_100km)  # not moved

    def test_a_dropped_link_is_not_counted(self):
        trip = TripComputer()
        trip.add(0, 100)
        trip.add(600, 100)
        self.assertEqual(trip.distance_km, 0)
        self.assertIsNone(trip.average_kmh)

    def test_no_fuel_data_gives_no_figure(self):
        trip = TripComputer()
        trip.add(0, 50)
        trip.add(1, 50)
        self.assertIsNone(trip.fuel_litres)


class RunTimerTests(unittest.TestCase):
    def test_zero_to_100_is_timed_from_the_last_standstill_sample(self):
        run = RunTimer()
        run.add(0, 0)
        run.add(1, 0)
        for i in range(1, 12):
            run.add(1 + i, i * 10)                 # 10 km/h a second
        self.assertAlmostEqual(run.times['0-100'], 10.0)

    def test_crossing_between_samples_is_interpolated(self):
        run = RunTimer()
        run.add(0, 0)
        run.add(4, 80)
        run.add(6, 120)
        self.assertAlmostEqual(run.times['0-100'], 5.0)
        self.assertAlmostEqual(run.times['0-60'], 3.0)

    def test_quarter_mile_time_and_trap_speed(self):
        run = RunTimer()
        run.add(0, 0)
        run.add(1, 144)                             # covers 20 m, then 40 m a second
        for t in range(2, 13):
            run.add(t, 144)
        self.assertAlmostEqual(run.times['quarter mile'], 1 + (QUARTER_MILE_M - 20) / 40)
        self.assertAlmostEqual(run.trap_kmh, 144)

    def test_no_run_without_a_standing_start(self):
        run = RunTimer()
        run.add(0, 30)
        run.add(1, 110)
        self.assertEqual(run.times, {})

    def test_stopping_starts_a_new_run(self):
        run = RunTimer()
        run.add(0, 0)
        run.add(2, 100)
        run.add(3, 0)
        self.assertEqual(run.times, {})

    def test_a_dropped_link_abandons_the_run(self):
        run = RunTimer()
        run.add(0, 0)
        run.add(30, 100)
        self.assertEqual(run.times, {})


if __name__ == '__main__':
    unittest.main()
