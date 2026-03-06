# RoboTwin Task Contract

Use this reference when creating or validating a new RoboTwin task env file.

## Core Loader Contract

- The task file lives at `envs/<task_name>.py`.
- The class inside the file must also be named `<task_name>`.
- RoboTwin loads tasks dynamically by importing `envs.<task_name>` and reading the same-named class.
- The class should inherit `Base_Task`.

## Required Methods

- `setup_demo(self, **kwags)`
- `load_actors(self)`
- `play_once(self)`
- `check_success(self)`

## Required Setup Pattern

`setup_demo` should call:

`super()._init_task_env_(**kwags)`

That base initialization is what prepares the scene, robot, cameras, actors, and stability checks.

## Priorities For This Skill

1. Make `load_actors` and initial placement plausible.
2. Make `check_success` reasonable for the described task.
3. Keep `play_once` structurally coherent, but do not over-invest in executable collection quality.

## Important Scope Note

For this skill, `play_once` does not need to be collection-ready or code-gen-quality. The downstream `code_gen/` flow is allowed to refine action logic later. Do not block the env creation task just because `play_once` is still approximate.

## Validation Expectations

- File name and class name match.
- The class inherits `Base_Task`.
- The four required methods exist.
- `setup_demo` calls `_init_task_env_`.
- The task can at least be initialized well enough to render the starting scene when the environment is healthy.

## Completion Standard

Do not mark the task complete until you have rendered at least one initial-scene preview and reviewed it for unreasonable placement.
