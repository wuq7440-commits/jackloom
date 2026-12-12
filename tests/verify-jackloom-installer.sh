#!/bin/sh

set -eu

repository_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
setup_script=$repository_root/setup.sh
test_root=$(mktemp -d "${TMPDIR:-/tmp}/jackloom-installer-test.XXXXXX")

cleanup() {
    rm -rf -- "$test_root"
}
trap cleanup EXIT

assert_true() {
    if ! "$@"; then
        printf 'Assertion failed: %s\n' "$*" >&2
        exit 1
    fi
}

run_setup() {
    target=$1
    shift
    printf '%s\n' "$target" "$@" | sh "$setup_script" 2>&1
}

target=$test_root/target-project
mkdir -p "$target"

fresh_output=$(run_setup "$target" plus '' '' '')
assert_true cmp "$target/.codex/config.toml" "$repository_root/.codex/config.plus.toml"
assert_true cmp "$target/.codex/agents/worker.toml" "$repository_root/.codex/agents/worker.toml"
assert_true test -f "$target/.agents/skills/jackloom/SKILL.md"
assert_true test ! -e "$target/.agents/skills/astra-orchestrator"
case "$fresh_output" in
    *'JackLoom skill installed'*) ;;
    *) printf '%s\n' 'Assertion failed: fresh installation did not report JackLoom.' >&2; exit 1 ;;
esac

legacy_path=$target/.agents/skills/astra-orchestrator
mkdir -p "$legacy_path"
printf '%s' 'local legacy content' > "$legacy_path/SKILL.md"

keep_output=$(run_setup "$target" '' n '' y n '')
assert_true test -d "$legacy_path"
case "$keep_output" in
    *'Legacy skill kept.'*) ;;
    *) printf '%s\n' 'Assertion failed: default migration did not preserve the legacy skill.' >&2; exit 1 ;;
esac

remove_output=$(run_setup "$target" '' n '' y n y)
assert_true test ! -e "$legacy_path"
case "$remove_output" in
    *'Removed legacy astra-orchestrator skill.'*) ;;
    *) printf '%s\n' 'Assertion failed: explicit migration did not remove the legacy skill.' >&2; exit 1 ;;
esac

outside_path=$test_root/outside-skill
mkdir -p "$outside_path"
ln -s "$outside_path" "$legacy_path"

link_output=$(run_setup "$target" '' n '' y n)
assert_true test -L "$legacy_path"
case "$link_output" in
    *'symbolic link'*) ;;
    *) printf '%s\n' 'Assertion failed: symbolic legacy skill was not rejected.' >&2; exit 1 ;;
esac

rm -- "$legacy_path"
mkdir -p "$legacy_path"
ln -s "$outside_path" "$legacy_path/nested-link"

nested_link_output=$(run_setup "$target" '' n '' y n)
assert_true test -L "$legacy_path/nested-link"
case "$nested_link_output" in
    *'symbolic link'*) ;;
    *) printf '%s\n' 'Assertion failed: nested symbolic legacy content was not rejected.' >&2; exit 1 ;;
esac

printf '%s\n' 'JackLoom POSIX installer checks passed.'
