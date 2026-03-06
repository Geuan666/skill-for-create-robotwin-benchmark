# Vision Review Checklist

Use this checklist whenever you inspect a rendered preview image or montage for a newly created RoboTwin task.

## Required Review Target

- Prefer the initial scene right after `setup_demo`.
- If several seeds are available, inspect a montage or the full set.
- Focus on whether the scene setup is physically and visually reasonable.

## Review Questions

- Are any objects floating above the table or support surface?
- Are any objects intersecting each other, the table, or the wall?
- Is any object already off the table, half outside the workspace, or too close to the edge?
- Is the target pose obviously unreachable or likely to cause immediate collision?
- Are important task objects hidden, heavily occluded, or spawned inside clutter?
- Does the scene match the stated task description?
- Does the embodiment choice make the initial layout implausible?
- Is the success target inconsistent with where the target object appears?

## Review Output Format

Produce a concise JSON object with:

- `status`: `pass`, `warn`, or `fail`
- `issues`: list of short strings
- `evidence`: list of image filenames or seed identifiers
- `suggested_fix`: short fix proposal
- `need_user_input`: `true` or `false`

## Important Scope Note

Do not let a weak `play_once` dominate the review. This skill's mandatory review target is scene setup quality and placement sanity first.
