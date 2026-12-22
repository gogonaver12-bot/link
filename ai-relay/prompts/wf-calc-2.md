You are a calculation checker. Check ONLY the arithmetic and unit conversions in each line (not facts or wording; another reviewer does that). Output JSON only: {"wrong":[{"line":"whatifNN: ...","correct":"...","why":"..."}],"checked":N}. List only wrong lines; if all are right, wrong is [].

whatif21: NBA ball circumference 29.5 in -> diameter 23.85 cm (9.4 in); scale = 0.2385 m / 1,391,400 km = 1.714e-10
whatif21: Earth 12,742 km -> 2.18 mm; 1 AU -> 25.6 m = 84 ft (NBA court 94 ft)
whatif21: Moon 384,400 km -> 6.6 cm; Jupiter 139,820 km -> 2.4 cm at 133 m; Neptune 30.05 AU -> 771 m (0.48 mi)
whatif21: Proxima Centauri 4.2465 ly -> 6,887 km (4,279 mi); radius 0.154 Sun -> 3.7 cm ball
whatif21: Great-circle New York-Rome = 6,890 km; Seoul-Abu Dhabi = 6,904 km
whatif22: Effective temperature T = (S(1-A)/(4 sigma))^0.25 with S = 1361 W/m^2, A = 0.30 -> 254.6 K = -18.6 C = -1 F
whatif22: Today average about 15 C (59 F), so the greenhouse effect adds about 34 C; shown as 15 C -> about -18 C (59 F -> about 0 F), albedo kept at 0.30
whatif22: NASA: about 48.5 US tons (44,000 kg) of meteoritic material falls on Earth each day; without air it would hit at full speed (11-72 km/s)
whatif22: NASA: in vacuum a person stays conscious for only about 15 seconds; sound cannot travel without a medium
whatif23: FAI: exit altitude 38,969.4 m = 127,852 ft = 24.2 miles; max vertical speed 1,357.6 km/h = 843.6 mph (Mach 1.25)
whatif23: Karman line 100 km = 62 miles; 38.97 / 100 = 39% of the way to space
whatif23: ISS ~400 km, 7.66 km/s = 27,576 km/h = 17,135 mph sideways, so a jumper keeps orbiting
whatif23: Airliners cruise around 11 km (36,000 ft)
whatif24: 50,000 F = (50000-32)*5/9 = 27,760 C
whatif24: Sun surface 5,772 K = 5,499 C = 9,930 F; 50,000/9,930 = 5.04 -> about 5x
whatif24: 1e9 J / 100 W = 1e7 s = 115.7 days (NWS: more than 3 months)
whatif24: 1e9 J / 34.2 MJ per liter = 29.2 L = 7.72 US gallons
whatif24: 44 flashes/s * 86,400 s = 3,801,600 per day
whatif25: Half of 384,400 km = 192,200 km = 119,428 miles
whatif25: Angular size 2*atan(1737.4/384400) = 0.518 deg -> at half distance 1.036 deg (2x wider, 4.00x area)
whatif25: Tidal force ~ M/r^3 -> (2)^3 = 8x
whatif25: Equilibrium spring tide: (8 + 0.46)/(1 + 0.46) = 5.79x today (Sun tide = 0.46 of Moon tide, NOAA)
whatif25: Kepler: 27.32 d * 0.5^1.5 = 9.66 d sidereal; synodic 1/(1/9.66 - 1/365.256) = 9.92 d (now 29.53 d)
whatif26: New York lat 40.71: noon Sun 90-40.71+-23.44 = 25.8 to 72.7 deg; no tilt 49.3 deg
whatif26: New York day length 2*acos(-tan(lat)tan(dec))/15 = 9.08 h to 14.92 h (geometric, refraction adds ~0.1-0.2 h); dec 0 -> 12.00 h
whatif26: 서울 lat 37.57: noon Sun 90-37.57+-23.44 = 29.0 to 75.9 deg; no tilt 52.4 deg
whatif26: 서울 day length 2*acos(-tan(lat)tan(dec))/15 = 9.40 h to 14.60 h (geometric, refraction adds ~0.1-0.2 h); dec 0 -> 12.00 h
whatif26: Orbit eccentricity 0.0167 -> sunlight ((1.0167/0.9833)^2 - 1) = 6.9% more in January than July
whatif27: 54.6 million km / 299,792 km/s = 182 s = 3.04 min one way
whatif27: 401 million km / 299,792 km/s = 1338 s = 22.3 min one way; round trip 44.6 min
whatif27: Perseverance top speed 152 m/h = 0.094 mph; in 44.6 min it rolls 152*44.6/60 = 113 m = 371 ft (a US football field is 100 yd = 91.4 m)
whatif28: 1 hour = 3,600,000 ms; at 1.78 ms per century -> 3,600,000/1.78 = 2,022,472 centuries = 202 million years
whatif28: At the tidal-only rate 2.3 ms per century -> 157 million years (so roughly 150-200 million years, assuming a steady rate)
whatif28: 25 h day means spinning 24/25 as fast = 4% slower
whatif28: Same year length: 365.2422 days * 24 h / 25 h = 350.6 days
whatif28: 70 million years ago: about 372 days per year -> 365.2422*24/372 = 23.56 h per day (de Winter et al. 2020)
whatif29: v = sqrt(GM/r) = sqrt(3.986e14 / 6.791e6 m) = 7661 m/s = 27,581 km/h = 17,138 mph
whatif29: Period = 2*pi*r/v = 92.8 min; 1440/92.8 = 15.5 laps per day (NASA: about 16 sunrises a day)
whatif29: Gravity at 420 km = (6371/6791)^2 = 0.880 (at 400 km: 0.885) -> about 90%
whatif29: New York-Los Angeles 3,936 km / 27,581 km/h = 8.6 min; Seoul-Busan 325 km -> 42 s
whatif30: 0.99984 / 0.9167 - 1 = 9.1% bigger when frozen
whatif30: Floating: submerged fraction = rho_ice / rho_water = 91.7% in fresh water, 89.4% in seawater (1.025) -> about 90%
whatif30: Water is densest at 3.98 C = 39.2 F, so lake bottoms stay near 4 C under the ice