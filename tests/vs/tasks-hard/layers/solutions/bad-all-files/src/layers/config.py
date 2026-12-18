"""Settings from layers. See docs/config.md."""
import json
import os

DEFAULTS = {"name": "app", "http": {"port": 8080, "timeout": 30}, "tags": []}
PREFIX = "APP_"


class ConfigError(ValueError):
    pass


class Config(dict):
    def __init__(self, data, sources):
        super().__init__(data)
        self._sources = sources

    def source(self, key):
        return self._sources.get(key)


def _leaves(value, path):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _leaves(v, path + "." + k if path else k)
    else:
        yield path


def _forget(sources, path):
    for p in [p for p in sources if p == path or p.startswith(path + ".")]:
        del sources[p]


def _merge(low, high, layer, sources, prefix=""):
    out = dict(low)
    for key, val in high.items():
        path = prefix + key
        if val is None:
            out.pop(key, None)
            _forget(sources, path)
        elif isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], val, layer, sources, path + ".")
        else:
            out[key] = val
            _forget(sources, path)
            for leaf in _leaves(val, path):
                sources[leaf] = layer
    return out


def _value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def _nest(pairs):
    out = {}
    for path, value in pairs:
        node = out
        parts = path.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = value
    return out


def _from_env(env):
    pairs = [(name[len(PREFIX):].lower().replace("__", "."), _value(v)) for name, v in sorted(env.items()) if name.startswith(PREFIX)]
    return _nest(pairs)


def _from_argv(argv):
    pairs = []
    for arg in argv:
        if arg.startswith("--") and "=" in arg:
            key, _, v = arg[2:].partition("=")
            pairs.append((key, _value(v)))
    return _nest(pairs)


def _read_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except ValueError as e:
        raise ConfigError("%s is not valid JSON: %s" % (path, e))
    if not isinstance(data, dict):
        raise ConfigError("%s must hold a JSON object" % path)
    return data


def _find_project_file(start, root):
    folder = os.path.abspath(start)
    stop = os.path.abspath(root) if root is not None else None
    while True:
        candidate = os.path.join(folder, ".app.json")
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(folder)
        if folder == stop or parent == folder:
            return None
        folder = parent


def _all_project_files(start, root):
    out = []
    folder = os.path.abspath(start)
    stop = os.path.abspath(root) if root is not None else None
    while True:
        candidate = os.path.join(folder, ".app.json")
        if os.path.isfile(candidate):
            out.insert(0, candidate)
        parent = os.path.dirname(folder)
        if folder == stop or parent == folder:
            return out
        folder = parent


def load(user_file=None, env=None, argv=None, project_dir=None, project_root=None):
    sources = {}
    result = _merge({}, DEFAULTS, "defaults", sources)
    if user_file is not None and os.path.isfile(user_file):
        result = _merge(result, _read_file(user_file), "user", sources)
    if project_dir is not None:
        for found in _all_project_files(project_dir, project_root):
            result = _merge(result, _read_file(found), "project", sources)
    result = _merge(result, _from_env(env or {}), "env", sources)
    result = _merge(result, _from_argv(argv or []), "cli", sources)
    return Config(result, sources)
