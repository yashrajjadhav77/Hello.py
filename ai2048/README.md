# ORION 2048

A small Android app that plays **any** 2048 game on your phone — a real Play Store app, not a
built-in game.

- **Reads the board** from a screenshot with on-device text recognition (ML Kit, no internet):
  every tile number becomes a box, the boxes group into 4 columns × 4 rows.
- **Picks the move** with a probability-pruned expectimax search (the classic 2048 AI heuristic:
  empty cells, merges, monotonicity, tile sum), iteratively deepened up to a 400 ms budget per
  move — depth 6-8 on a normal phone. No AI model, no network.
- **Swipes** with an AccessibilityService gesture — the same way a finger does.
- A **floating “2048 AI” button** shows the moves and starts/stops the player.

## Install and play

1. Install the APK.
2. Open **ORION 2048** → *Turn on the accessibility service* → pick **ORION 2048**.
3. *Allow the floating button* (display over other apps).
4. Open your 2048 game, make a few moves until every row and column has a tile, then tap the
   floating **2048 AI** button (or Start in the app). Tap again to stop.

## Build

Built on GitHub Actions (`.github/workflows/ai2048-apk.yml`): Gradle 8.11 + AGP 8.7, Kotlin,
compileSdk 35, minSdk 30 (AccessibilityService.takeScreenshot needs Android 11+).
Every push to `ai2048/**` builds the APK and publishes the release `ai2048-v1.0.2`.

## Limits

- Android 11 (API 30) or newer.
- The board is found from the picture (the big square that is not the page background), so it
  reads from the first move, with only the two starting tiles.
- The game must be the app on screen; the service reads the screen, not other apps in the back.
