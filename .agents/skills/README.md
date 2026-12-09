# ESP-Mosaico repository skills

These shared skills are versioned with the workspace in `.agents/skills/`.
Read [AGENTS.md](../../AGENTS.md) for repository-wide rules and task-level routing.
Select each skill from the user's task and its stated scope. A task may use several
skills, but each skill must remain independent: no peer names, discovery, loading,
or links to another skill's instructions or resources. Keep its own prerequisites,
workflow and outputs explicit; reference shared docs, source and tools directly.
Developer-facing guides start at the [documentation index](../../docs/README.md).

## Skill list

| Skill | Purpose |
|-------|---------|
| [`mosaico-ui`](mosaico-ui/SKILL.md) | Create or improve device UI, prioritizing simulator validation after design confirmation and before device validation. |
| [`espressif-env-setup`](espressif-env-setup/SKILL.md) | Install a fresh ESP-IDF, ESP-AT, or ESP-ADF environment and verify the first build. |
| [`idf-low-noise-build`](idf-low-noise-build/SKILL.md) | Run low-noise ESP-IDF builds with complete logs and focused failure diagnostics. |
| [`mosaico-device-operations`](mosaico-device-operations/SKILL.md) | Diagnose live devices, install/update applications, or recover through mosaico.py with identity and outcome verification. |
| [`gsp-sim`](gsp-sim/SKILL.md) | Preview GSP apps on PC with sim_bridge by default (esp-gsp 1.5.1). |
| [`mosaico-power`](mosaico-power/SKILL.md) | Adapt and measure device power: DFS, display transfers, OLED colors/brightness, light sleep and wake behavior. |
| [`mosaico-game-development`](mosaico-game-development/SKILL.md) | Prefer Raylib Lite Engine for games; validate visuals and gameplay in the simulator before device validation. |
| [`todo`](todo/SKILL.md) | Read `docs/kr/todo.md`, review and propose improvements before executing, reset `todo.md` on success, and auto-commit/push to `main`. |
| [`push`](push/SKILL.md) | Review uncommitted workspace changes, generate a summarized Conventional Commit message, commit, and push to `origin`. |
| [`anidot-gen`](anidot-gen/SKILL.md) | Generate and validate `anidot-spec.md` compliant Scene JSON v1 from text prompts and optional reference images (Mode A direct / Mode B+A hybrid). |
