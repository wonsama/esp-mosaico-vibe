# ESP-Mosaico Agent Rules

Select task-relevant [skills](.agents/skills/README.md) at the task level.
User guides start at [docs](docs/README.md).

Use **Vibe Mode** for ESP-Mosaico’s retained firmware and **ROM Download Mode**
for the chip’s download program. See [device modes](docs/device-modes.md).
`Recovery` remains in existing component names, commands, protocol fields and ABI.

## Repository boundaries

- User applications belong in `projects/`; settings in `.mosaico.json`.
  Public tooling/templates belong in `submodule/esp-mosaico-utils/mosaico-tools`;
  The Vibe Mode firmware bundle lives in utils' `firmware/recovery/`.
  Recovery staging, application integration, the public ABI and firmware
  fixtures belong in utils' `mosaico-tools/`. Current-source Vibe Mode work
  requires a separate firmware project.
- Product board support and peripheral examples belong in `submodule/esp-mosaico-bsp/`.
  Game runtime, complete reference games, behavior tests and native example Board
  adapters belong to upstream Raylib Lite Engine. Firmware uses the pinned Registry
  component; Host/example tools use the verified cache from `python mosaico.py game prepare`.
  Initialize and inspect only needed submodules. Follow the [game guide](docs/game-development.md) for native adapters and product integration.
- Keep user documentation in `docs/`, indexed by `docs/README.md`; keep root
  English/Chinese READMEs aligned and short. Component API/protocol docs stay with owners.
- Agent guidance/tools belong in `.agents/`, shared skills in version-controlled
  `.agents/skills/`, local analysis in `.agents/analysis/`; this is not a secrecy boundary.

## Espressif MCP services

When available, use `esp-component-registry` for components and `esp-pilot` for
multimedia and Board Manager references. Before integration, follow
[MCP guidance](docs/mcp-servers.md#services-and-when-to-use-them) for source/version
checks; remote recommendations do not override this repository's workflows.

## Engineering rules

- Keep modules focused, with explicit responsibilities, ownership and data flow.
  Keep public interfaces small and implementation details private; avoid circular dependencies.
- Keep functions reviewable and source files under 1500 lines where practical.
  Split by responsibility rather than adding deeply nested branches or meeting a line limit.
- Use named constants, enums or shared configuration for domain values and resource limits.
- Check fallible operations, handle allocation failures and roll back partial initialization.
  Give mutable state and resources explicit owners and lifetimes; synchronize cross-task
  access or document a single-owner design. Document shared services and singletons.
- Follow owning-component conventions; do not rewrite upstream code solely for style.
  ESP-IDF application conventions are scoped to [projects/AGENTS.md](projects/AGENTS.md).

## Environment and builds

- Use Python **3.10+** and Git **2.28+** for project creation, target **esp32s31**, and ESP-IDF at exactly
  **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**, not the latest `master`.
- Before ESP-IDF work, verify the actual checkout against the pinned SHA and load
  [build doctor/build workflow](.agents/skills/idf-low-noise-build/SKILL.md) for environment checks and builds.
- If the pinned checkout is missing, use [environment setup](.agents/skills/espressif-env-setup/SKILL.md)
  and verify a first build. This repository authorizes that fresh installation without
  another request, overriding the skill's explicit-install trigger. Use standard paths
  when unspecified and preserve other SDK checkouts.

## Application development

- Before creating an app, read the [project guide](docs/project-init.md) and use
  `python mosaico.py project init <name>` with utils' Hello World template.
  For games, follow the [game guide](docs/game-development.md) and use
  `python mosaico.py game create <name> --template ...`.
- **Per-app project documentation (`docs/kr/projects/<app_name>/`)**: Whenever a
  new application or game is created under `projects/<app_name>/`, automatically
  create `docs/kr/projects/<app_name>/` and record key project artifacts there
  (design/specification, UI/visual design decisions, implementation notes, and
  important action items / milestones), and index them in `docs/kr/README.md`.
  Keep `docs/kr/projects/<app_name>/` updated automatically as major design
  changes or action items are completed.
- For device UI, prefer GSP and load [mosaico-ui](.agents/skills/mosaico-ui/SKILL.md);
  for GSP also load [gsp-sim](.agents/skills/gsp-sim/SKILL.md).
- For games, prefer Raylib Lite Engine and load
  [mosaico-game-development](.agents/skills/mosaico-game-development/SKILL.md).
- Confirm unsettled UI designs before implementation; reuse existing confirmation.
  Validate shared native UI/game behavior in the simulator before device validation.
  Start on hardware only for hardware-dependent issues or unavailable simulator coverage,
  and state remaining validation gaps. Follow the selected skills for validation steps.

## Retained Recovery contract

Unless the developer approves another architecture, every application must:

- Preserve the retained firmware's immutable partition prefix and keep the OTA writer
  only in Vibe Mode. Before application integration changes, read and follow the
  [public integration contract](submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md).
- Before installation or update, follow [update selection](docs/mosaico-cli.md#select-an-update-method);
  never reshape the partition layout to bypass compatibility checks.
- Vibe Mode always assigns High-Speed USB to ESP-Iris; normal applications follow
  the [transport rules](docs/mosaico-cli.md#debugging-and-recovery-entry-points), including documented product exceptions.

## Device operations and acceptance

- Treat requests to “flash/burn firmware”, “烧录”, “刷机” or “下载固件” as device
  installation/update tasks; these words do not select ROM Download Mode.
  Before device work, load [mosaico-device-operations](.agents/skills/mosaico-device-operations/SKILL.md)
  and follow its ownership, target selection, evidence and acceptance workflow.
- Use only `python mosaico.py` for device operations. Do not invoke `idf.py flash`,
  `idf.py app-flash`, `esptool` writes or ESP-Iris device-write commands directly,
  guess flash offsets or bypass compatibility checks. Public integration docs, BSP
  flash/monitor instructions and build output do not override this workspace restriction.
- Coordinate ownership before connecting; follow active operation/takeover records before new writes.
  Never change boards after failed explicit selection or while awaiting reconnection.
- Never stop another client's Gateway to obtain a device or open USB/serial directly
  while Gateway owns it.
- Require live identity/state evidence and intended product behavior for acceptance;
  follow [evidence checks](docs/project-gateway.md#live-evidence-and-next-steps).
- Preserve structured evidence/raw logs and let `mosaico.py` save valid core dumps
  before destructive operations. Upload, reconnect or reachable Vibe Mode is not acceptance.
- For provisioning and recovery, follow the device skill and
  [update selection](docs/mosaico-cli.md#select-an-update-method). Manual ROM entry is the last resort.
- Never erase the whole flash merely to restore connectivity, or overwrite credentials,
  identity, Vibe Mode data or partitions without explicit user authorization.

## Local host & workflow notes

For fast builds and device delivery in this workspace, consult
[local build/deploy notes](docs/kr/workspace/build-and-deploy-notes.md) before troubleshooting:

- Store new Korean documentation under `docs/kr/` (`docs/kr/guides/` for upstream doc translations, `docs/kr/workspace/` for local environment/workflow notes, `docs/kr/projects/<app_name>/` for per-app docs; keep only `README.md` and `todo.md` at `docs/kr/` root) and index it in `docs/kr/README.md`.
- Pinned ESP-IDF checkout lives at `/Users/wonsama/esp/esp-idf-master`
  (`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`); its Python venv
  (`/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env`) has `pillow` and `numpy`
  installed for Raylib asset packing.
- When `HTTP_PROXY`/`HTTPS_PROXY` is present in the shell, always pass
  `NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost` for `mosaico.py iris ...`
  commands so localhost Gateway `/v2/health` checks do not fail with `Project Gateway exited`.
- Install Raylib Lite Iris game bundles from inside `projects/<game>` using
  `python ../../mosaico.py iris system-update --bundle "<abs-path-to-.irisfw>"`
  (`--bundle` cannot be combined with `--project`, and `--project` alone fails with
  missing `gen_bmgr_codes`).
- On macOS Apple Clang 21, `game sim` requires `return;` on a separate line in the cached
  `raylib_lite_renderer.c` (`-Wmisleading-indentation`); re-apply if the toolchain cache
  under `.codex-runs/mosaico/toolchains/` is recreated.
- `mosaico.py doctor` reports 2 USB entries per single physical ESP-Iris 0.2 board
  (`console` + `data` CDC interfaces with the same `serial_number`).
- `mosaico.py project init <name>` only allows ASCII letters, digits, and underscores
  (no hyphens; e.g. use `flow_text`, not `flow-text`).
- Pinned ESP-IDF 6.2 moved `cJSON` out of built-in components: declare
  `espressif/cjson: "*"` in `main/idf_component.yml` and require `espressif__cjson`
  instead of `json`.
- When enabling both BT/NimBLE and Wi-Fi in an app, raw `idf.py build` fails on
  bootloader size (`0x6120 > 0x6000`). Normal Mosaico apps reuse the retained Vibe Mode
  bootloader: keep `CONFIG_APP_BUILD_BOOTLOADER=n` and build with `idf.py app` or
  `mosaico.py iris system-update --project projects/<app>` (`system-update-bundle`).
- When invoking FreeType 2 directly inside a GSP custom canvas draw callback, raise
  `esp_gsp` render stack to `32768` (`esp_gsp_esp_lcd_config_t.task_stack_size` and
  `CONFIG_ESP_GSP_RENDER_TASK_STACK_SIZE`), and when combining BLE + Wi-Fi/ESP-NOW +
  FreeType, offload stacks/buffers to PSRAM to avoid CO5300 OLED QSPI DMA
  `ESP_ERR_NO_MEM`: set `config.task_stack_psram = true` (provided render callbacks do
  no Flash/NVS I/O), `CONFIG_FREERTOS_TASK_CREATE_ALLOW_EXT_MEM=y`,
  `CONFIG_ESP_GSP_RENDER_TASK_STACK_PSRAM=y`, `CONFIG_BT_NIMBLE_MEM_ALLOC_MODE_EXTERNAL=y`,
  `CONFIG_SPIRAM_TRY_ALLOCATE_WIFI_LWIP=y`, `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=2048`,
  `CONFIG_SPIRAM_MALLOC_RESERVE_INTERNAL=65536`, and keep
  `CONFIG_ESP_WIFI_RX_BA_WIN <= 2 * CONFIG_ESP_WIFI_STATIC_RX_BUFFER_NUM` (e.g. both `6`).
  Delete `projects/<app>/build/sdkconfig` before rebuilding whenever `sdkconfig.defaults`
  changes, and check live logs via
  `mosaico.py iris logs --project projects/<app> --snapshot --disable-auto-color`
  (not `--tail`/`--duration`) to catch silent DMA/render errors that screenshots hide.

## Git automation & auto-commit workflow

This workspace is managed on a single `main` branch tracking the user's fork
(`origin` = `wonsama/esp-mosaico-vibe`, `upstream` = `esp-mosaico/esp-mosaico-vibe`):

- **Session start (`upstream` sync)**: `.agents/hooks.json` runs
  `.agents/hooks/sync-upstream.sh` on `SessionStart` to `git fetch upstream` and
  `git rebase upstream/main` (when on clean `main`), then update submodules and sync
  `origin/main`. If a conflict or dirty-tree skip is reported, notify the user clearly.
- **Auto-commit & push on task completion**: Whenever a requested task creates, edits,
  or deletes tracked/workspace files in the root repository (excluding `projects/`,
  which holds independent Git repositories via `.git/info/exclude`), before giving the
  final reply (unless the user explicitly asks not to commit/push):
  1. Inspect `git status --short` and `git diff --stat` to verify no secrets, build
     artifacts, or nested `projects/` entries are staged.
  2. Generate a concise, descriptive Conventional Commit message (`docs:`, `feat:`,
     `fix:`, `chore:`, etc.) summarizing the completed work and commit to `main`.
  3. Push to `origin/main` (`git push origin main`, or `--force-with-lease` immediately
     after a rebase) and report the commit hash and push status in the final reply.
  4. Read-only questions or tasks with no root-repository file changes require no commit.
  5. `.agents/hooks/check-uncommitted.sh` (`Stop` hook) acts as a safety net if
     uncommitted changes or unpushed commits remain on `main`.
