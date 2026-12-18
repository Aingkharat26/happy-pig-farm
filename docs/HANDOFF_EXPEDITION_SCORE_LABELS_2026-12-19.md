# Expedition picker and team score

Raise a Piggy! [BETA], place 117448148254928. Saved in Team Create as version 860.

The picker previously labelled each solo or co-op card with base combat power in Studio, while the team preview included the pig's expedition score. Cards now show the per-pig score returned by the same calculator used for sorting and team totals. The solo team summary identifies any extra set bonus. Expedition formulas and server validation were left intact.

## Play Mode verification

Opened the actual solo picker and confirmed all pig scores and the team label fit. Piggy displayed 315 after a base 67 plus 185 weight points was multiplied by the 1.25 theme bonus. The shared calculator returned the same solo total for that pig. A read-only two-pig calculation produced a card subtotal of 408 and a team total of 448 with a 10% relic set bonus. No expeditions were launched during this test. Client and Server Console reported zero Script Errors.

Studio path `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI`. Git's existing cards had already been using the score under the older power label. This change updates both copies to the explicit score label and bonus breakdown.
