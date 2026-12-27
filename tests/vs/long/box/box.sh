# Sourced by run-long.sh, not run by itself: the box. With VS_BOX=podman or docker every claude call of a run executes in a
# container with a /tmp and /var/tmp of its own. The container lives for one call, so that nothing the call started goes on;
# the two temp volumes live for the whole run, resumes included, and carry the run id as the container does.
# Sets box, box_image, box_cpus, box_memory and cur_box. The caller has base, envargs, passed_env and bounded.

box="${VS_BOX:-}"
case "$box" in ''|podman|docker) ;; *) echo "error: VS_BOX is podman or docker, not: $box" >&2; exit 2 ;; esac
box_image="${VS_BOX_IMAGE:-vs-long-box}"
box_cpus="${VS_BOX_CPUS:-2}"; box_memory="${VS_BOX_MEMORY:-4g}"
num VS_BOX_CPUS "$box_cpus"
printf '%s\n' "$box_memory" | grep -qE '^[1-9][0-9]*[mg]$' || { echo "error: VS_BOX_MEMORY is a size such as 4g or 512m, not: $box_memory" >&2; exit 2; }
box_id=""; box_userns=""; cur_box=""

# the one way to the container engine (box_exec replaces its shell with it, so it names it itself)
engine() { "$box" "$@"; }
box_name() { echo "vs-long-$1"; } # <run id>

# box_check <the version of Claude Code the runner records>: the image is there and holds that version. Sets box_id, so that
# every call runs the same image even when the name moves on.
box_check() {
  local inside
  box_id="$(engine image inspect --format '{{.Id}}' "$box_image" 2>/dev/null)" && [ -n "$box_id" ] \
    || { echo "error: there is no image $box_image, or $box does not answer. CONTRIBUTING.md says how to build it. Nothing was started." >&2; exit 2; }
  inside="$(engine run --rm --network=none "$box_id" claude --version 2>/dev/null | head -1)"
  [ "$inside" = "$1" ] || { echo "error: the box holds Claude Code '${inside:-none}' and this run records '$1'. Build $box_image for that version. Nothing was started." >&2; exit 2; }
  # rootless podman maps the user of this shell to root in the box unless told to keep it, and claude should not be root
  [ "$box" != podman ] || [ "$(engine info --format '{{.Host.Security.Rootless}}' 2>/dev/null)" != true ] || box_userns=--userns=keep-id
}

# box_start: the container of cur_box for the next call. Mounted from this machine: the work folder of the run (world, queue,
# home and tmp) at the same path, and nothing else. On macOS the engine's machine sees /private/var and not /var.
box_start() {
  engine rm -f "$cur_box" >/dev/null 2>&1 # left by a runner that was killed hard
  # shellcheck disable=SC2086
  engine run -d --name "$cur_box" --init --cpus "$box_cpus" --memory "$box_memory" --user "$(id -u):$(id -g)" $box_userns \
    --security-opt label=disable -v "$(phys "$base"):$base" -v "$cur_box-tmp:/tmp" -v "$cur_box-vartmp:/var/tmp" \
    "$box_id" sleep infinity >/dev/null
}

# box_exec <folder> <command...>: replaces the shell with the command in the container, with the environment of envargs.
# What was passed on from the shell of the user, keys among it, goes by name only: the engine reads the value from its own
# environment, so it is on no command line.
box_exec() {
  local dir="$1" e n flags=(); shift
  for e in "${envargs[@]}"; do
    n="${e%%=*}"
    case "$n" in
      PATH) flags+=(--env "PATH=$base/world/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin") ;;
      LANG) flags+=(--env LANG=C.UTF-8) ;;
      *) case " $passed_env " in *" $n "*) flags+=(--env "$n") ;; *) flags+=(--env "$e") ;; esac ;;
    esac
  done
  exec "$box" exec -i -w "$dir" "${flags[@]}" "$cur_box" "$@"
}

box_remove() {
  engine kill "$cur_box" >/dev/null 2>&1
  engine rm -f "$cur_box" >/dev/null 2>&1
  ! engine container inspect "$cur_box" >/dev/null 2>&1
}
# box_stop: ends the container of cur_box with all that runs in it. Only that one.
box_stop() {
  [ -n "$cur_box" ] || return 0
  bounded 120 box_remove || echo "warning: the container $cur_box could not be removed. Remove it: $box rm -f $cur_box" >&2
  cur_box=""
}
# box_drop <run id>: the temp volumes of a run whose session is over
box_drop() {
  local name; name="$(box_name "$1")"
  engine volume rm -f "$name-tmp" "$name-vartmp" >/dev/null 2>&1 \
    || echo "warning: the volumes $name-tmp and $name-vartmp could not be removed. Remove them: $box volume rm $name-tmp $name-vartmp" >&2
}
