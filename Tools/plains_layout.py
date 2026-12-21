"""Where things lie on /Game/Maps/Plains, in cm from the middle (the camp). Read by plains_ground.py (the ground shows
the beds) and build_plains.py (the land is shaped and the beds are marked for the game)."""
# what the bed holds, x, y, reach, how far the land is pushed down (or up)
DEPOSITS = [("Stone", 24000, 9000, 3400, -260), ("IronOre", -21000, 16000, 2800, 170), ("Coal", 5000, -27000, 2800, -130)]
# wet hollows: x, y, reach, depth. The ground turns to mud below 60 cm under level.
HOLLOWS = [(9000, 16000, 3000, -190), (-11000, -9500, 2600, -170), (-30000, -6000, 4200, -230), (33000, -18000, 3800, -210), (-4000, 38000, 3600, -200)]
# low hills: x, y, reach, height
HILLS = [(30000, 30000, 9000, 420), (-36000, 24000, 11000, 520), (-22000, -32000, 9000, 380), (40000, -42000, 12000, 560), (52000, 6000, 8000, 300)]
