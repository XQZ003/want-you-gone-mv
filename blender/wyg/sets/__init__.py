"""Ordered chain of sets (name, module). Each module has build(origin) -> stage.Set."""
REGISTRY = [
    ('s00', 's00_glados'),
    ('s03', 's03_ha'),
    ('s04', 's04_cake'),
    ('s05', 's05_coaster'),      # v7: v3's void, a coaster fall (s05_dive = v6, s05_freedom = v3-v5; kept, not used)
    ('s06', 's06_flap'),
    ('s07', 's07_turrets'),
    ('s08', 's08_grill'),
    ('s09', 's09_vintage'),
    ('s11', 's11_awaken'),
    ('s12', 's12_relax'),        # v5: was s12_hourglass (file kept, no longer used)
    ('s13', 's13_vault'),        # v5: was s13_countdown (file kept, no longer used)
    ('s14', 's14_chamber'),
    ('s16', 's16_elevator'),
    ('s17', 's17_goodbye'),
    ('s18', 's18_rain'),
    ('s20', 's20_delete'),
    ('s22', 's22_disaster'),
    ('s23', 's23_funnel'),
    ('s24', 's24_moon'),
    ('s25', 's25_ascent'),
    ('s27', 's27_surface'),
    ('s28', 's28_epilogue'),     # v10 (G34): the game's own epilogue, with its voices (s28_stinger = v7-v9; kept, not used)
]
