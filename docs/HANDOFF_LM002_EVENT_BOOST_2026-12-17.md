# Hand-off Log — LM002 SleighShow Christmas Event Boost (2026-12-17)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 787` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`ServerScriptService.Services.SleighCoinService`**:
  - Added `isSantaEventActive()` checking `ReplicatedStorage:GetAttribute("SantaEvent_State") == "Active"` or `ReplicatedStorage:GetAttribute("SantaEvent_Active") == true`.
  - When the Christmas/Santa Event is active during `LM002` `SleighShow`:
    - **Coin value X2:** `amount = amount * EVENT_COIN_MULT` (`EVENT_COIN_MULT = 2`, so Common `60–114`, Medium `116–176`, Rare `178–240` coins per drop).
    - **Drop count 1.5x:** `maxDrops = math.ceil(MAX_DROPS_PER_SHOW * 1.5)` (`5` drops per show instead of `3`), with `EVENT_DROP_INTERVAL = 1.8`s (`1.6s, 3.4s, 5.2s, 7.0s, 8.8s`, all within `FLY_DROP_START..FLY_DROP_END = 1.4..9.4`).

## 3. Next Steps
- Test in Play mode while triggering `/santaevent` (or Admin Panel -> Start Santa Event) and observing `LM002` `SleighShow` dropping 5 coins with 2x coin rewards.
