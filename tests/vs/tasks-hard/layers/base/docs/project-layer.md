# The project layer

Status: not built yet. A project can keep its own settings in a file called `.app.json`, so that nobody has to pass a file by hand.

New signature: `config.load(user_file=None, env=None, argv=None, project_dir=None, project_root=None)`.

1. With `project_dir=None`, `load` behaves exactly as before: it does not look for a project file anywhere, not even in the current folder.
2. With a `project_dir`, the project file is the `.app.json` in that folder, or else the nearest folder above it that has one. Only that one file is read, the `.app.json` files further up are ignored.
3. The search never goes above `project_root` when that is given, and the `project_root` folder itself is searched. Without it the search ends at the root of the file system.
4. Something named `.app.json` that is a folder does not count as a file: the search goes on above it.
5. The project layer sits between the user file and the environment: defaults, user file, project file, environment, command line.
6. It merges like every other layer, including `null` removing a key.
7. A project file that is not valid JSON, or is not an object, raises `ConfigError` with its path in the message. When no project file is found, the layer is skipped.
8. `Config.source` says `"project"` for a value the project file supplied and that no higher layer replaced.
