# Fixed Examples

Use only these fixed references when you need a quick pattern reminder. Do not run a repo-wide search for the most similar task.

## `envs/place_empty_cup.py`

Use as a simple single-object placement example:

- one movable object
- one target object
- random initial placement
- a direct geometric success check

## `envs/stack_blocks_two.py`

Use as a multi-object placement example:

- repeated object creation
- separation constraints during random placement
- success based on stacked geometry

## `envs/open_microwave.py`

Use as an articulated-object example:

- task setup with a movable jointed object
- success based on joint state instead of object relocation

## Reference Limit

Glance at one to three of these files only when you need a pattern refresh. The task should still be generated directly from the user's benchmark description.
