"""The Lion and the Mouse: one real valley, from morning to evening, and a river in the forest."""
from kit import any_of, mixed, oval, register, wavy

GOLD, STRAW = (2.1, 1.25, 0.42), (1.9, 1.25, 0.55)
PLACES, place = register()

def valley(p, stand_clear, seed=1, trees=((-6.4, -5.6, 4.2, 30), (5.6, -7.6, 5.0, 200), (-12, -14, 5.5, 90), (13, -20, 6, 20)), stones=True, dry=GOLD):
    soil = mixed('soil', ['dry_ground_01', 'red_laterite_soil_stones'], 1.7, tint=(0.82, 0.62, 0.38), far=(0.2, 0.125, 0.045)); page = mixed('page', ['dry_ground_01', 'red_laterite_soil_stones'], 1.4, tint=(0.86, 0.66, 0.42), patch=1.1)
    p.land(soil, rise=0.6, seed=seed, far=0.35); p.book(page, (.42, .12, .05))
    clear = lambda x, z: p.on_page(x, z) and stand_clear(x, z)
    grown = lambda x, z: 0.0 if clear(x, z) else min(1, max(0, 0.74 + 0.5 * wavy(x * 1.7, z * 1.9, seed + 5)))
    p.turf(['grass_medium_01', 'grass_medium_02'], 1300, tall=1.7, thin=grown, seed=seed, tint=dry, z0=-15, x0=-14, x1=14, page=0.55)
    # Shorter right in front of the book, so that it does not hide the pages.
    p.turf(['grass_medium_01', 'grass_medium_02'], 130, tall=2.6, thin=lambda x, z: grown(x, z) * (0 if p.on_page(x, z) else 1), seed=seed + 9, tint=STRAW, z0=-44, x0=-32, x1=32, cell=1.4)
    for x, z, tall, turn in trees: p.put('island_tree_02', x, z, tall=tall, turn=turn, tint=(1.35, 1.12, 0.6), through=0.5)
    p.strew(['searsia_lucida', 'wild_rooibos_bush', 'shrub_02'], 30, -26, 26, -46, -6.5, (0.4, 1.0), tint=(1.6, 1.35, 0.8), through=0.5)
    if stones:
        p.strew(['namaqualand_boulder_03', 'namaqualand_boulder_05', 'namaqualand_boulder_06'], 12, -17, 17, -26, -5, (0.35, 1.1), sink=0.14)
        p.strew(['namaqualand_boulder_04', 'namaqualand_boulder_06'], 5, -2.8, 2.8, -1.62, -1.0, (0.12, 0.26), sink=0.03, clear=clear)

@place('lion-1')
def morning(p):
    p.sky('kiara_3_morning', look=0.42, ev=1.35, sun=3.0, colour=(1, .86, .66))
    valley(p, any_of(oval(0.3, 0.75, 1.45, 0.62), oval(-1.26, 1.33, 0.4, 0.3), oval(2.16, 1.08, 0.32, 0.3)))

@place('lion-2')
def noon(p):
    p.sky('kiara_5_noon', look=0.2, ev=1.0, sun=2.6, colour=(1, .94, .84))
    valley(p, any_of(oval(0.9, 0.7, 1.3, 0.62), oval(-1.0, 1.22, 0.42, 0.3), oval(-2.16, 0.8, 0.34, 0.3)), seed=4, trees=((6.8, -5.2, 4.4, 120), (-5.2, -8.4, 5.2, 310), (-14, -15, 5.5, 10), (11, -22, 6, 70)))

@place('lion-3')
def afternoon(p):
    p.sky('kiara_7_late-afternoon', look=0.36, ev=1.35, sun=2.8, colour=(1, .82, .58))
    valley(p, any_of(oval(-0.96, 0.74, 1.35, 0.62), oval(1.02, 1.22, 0.4, 0.3), oval(2.16, 0.74, 0.32, 0.3)), seed=7, trees=((-7.2, -6.6, 4.8, 220), (4.6, -9.2, 4.6, 80), (9.5, -12.5, 5.4, 180), (-15, -22, 6, 140)))

@place('lion-5')
def evening(p):
    p.sky('kiara_8_sunset', look=0.55, ev=1.7, sun=2.4, colour=(1, .62, .32), photo_sun=2)
    p.haze, p.mist, p.thick = [0.95, 0.68, 0.45], 46, 0.42
    valley(p, any_of(oval(0, 0.84, 1.5, 0.66), oval(-1.98, 0.98, 0.34, 0.3), oval(1.86, 1.36, 0.34, 0.3)), seed=10, trees=((-6.6, -6.2, 4.6, 60), (6.9, -7.0, 4.9, 250), (-3.6, -16, 5.4, 200), (12.5, -19, 6, 0)), dry=(2.0, 1.2, 0.45))
