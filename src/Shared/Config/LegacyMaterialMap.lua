--!strict
-- [RemoveLegacyMats 2026-12-18] old materials M001-M006 were removed from the game (owner request).
-- Any old id still found in saved data, old mail or stored rewards is converted 1:1 to the new material below.
-- Commons -> early commons, rares -> early rares, old legendaries -> zone 5/6 rares (same theme where possible).
return table.freeze({
    M001 = "M101", -- Meadow Herb      -> Glow Cap (zone 1 common)
    M004 = "M103", -- Golden Wheat     -> Pirate Doubloon (zone 2 common)
    M002 = "M102", -- Moon Mushroom    -> Fairy Clover (zone 1 rare)
    M005 = "M104", -- Mystic Spore     -> Treasure Map Scrap (zone 2 rare)
    M003 = "M110", -- Starlight Crystal-> Aurora Crystal (zone 5 rare)
    M006 = "M112", -- Starlight Ore    -> Dragon Scale (zone 6 rare)
})
