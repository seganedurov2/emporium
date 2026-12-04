# Emporium Web → python_core Migration Inventory

## Source
- Repo: seganedurov2/seganedurov2.github.io (Emporium web build)
- Cloned to: C:\Temp\kilo\seganedurov2.github.io
- Key bundles: assets/game-engines-*.js, assets/index-*.js, assets/react-vendor-*.js

## Status
Full automated migration of the entire web client in one step is not feasible. This inventory seeds M2. Next steps: extract engine list from game-engines bundle, map to python_core/engines, identify gaps.

## Bundles
- game-engines-BfGifhjQ.js — core game logic (target for parity audit)
- index-DXNHfSZD.js — app shell
- react-vendor, ui-vendor, three-stdlib — UI/3D (out of scope for core port)

## Next actions
1. Parse game-engines bundle exports → compare to python_core/src/emporium_core/engines.
2. List missing engines/content.
3. Implement gaps engine-by-engine with tests.