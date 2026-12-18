# Settings

`config.load(user_file=None, env=None, argv=None, project_dir=None, project_root=None)` returns a `Config`, a dict of the settings.

**Layers.** From lowest to highest: the defaults in `config.DEFAULTS`, the user file, the project file (see `project-layer.md`), the environment, the command line. A higher layer wins.

**Merging.** Dicts merge key by key, at every depth. Everything else (numbers, text, lists) is replaced as a whole, a list is never joined with another one. A key set to `null` in a higher layer removes the key from the result, whatever a lower layer set.

**Files.** A file is a JSON object. A `user_file` that does not exist is skipped. One that exists but is not valid JSON, or is not an object, raises `ConfigError` with the path in the message.

**Environment.** `env` is a dict. A name `APP_HTTP__PORT` sets `http.port`: the prefix `APP_` is dropped, `__` means one level down and the rest is lower case. A value that is valid JSON is parsed (`9090` is a number), anything else stays text.

**Command line.** `argv` is a list of `--key=value` or `--a.b=value`, with the value read like an environment value.

**Where a value came from.** `Config.source("http.port")` says `"defaults"`, `"user"`, `"project"`, `"env"` or `"cli"`, the highest layer that supplied that value. It takes the dotted path of a value that is not a dict, and gives `None` for a key that is not in the result.
