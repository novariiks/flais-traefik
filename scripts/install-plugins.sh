#!/bin/sh
# Run from the repository root, with Go available. Downloads happen at build time.
set -eu

plugin_root="${1:-/plugins-local}"
export GOTOOLCHAIN=local GOFLAGS=-mod=readonly

go mod download
go mod verify
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
# The imports in plugins.go declare the plugins to install. Ask Go to resolve
# their modules rather than maintaining a second list here.
go list -f '{{range .Imports}}{{println .}}{{end}}' . >"$workdir/plugins"
go mod vendor -o "$workdir/vendor"

# Keep the manifest, assets, and license from the complete module. Module
# archives retain vendor metadata but omit vendored dependency source.
installed=0
while IFS= read -r plugin; do
  [ -n "$plugin" ] || continue
  module=$(go list -f '{{.Module.Path}}' "$plugin")
  source=$(go list -m -f '{{.Dir}}' "$module")
  destination="$plugin_root/src/$module"
  mkdir -p "$destination"
  cp -R "$source/." "$destination/"
  mkdir -p "$destination/vendor"
  cp -R "$workdir/vendor/." "$destination/vendor/"
  rm -rf "$destination/vendor/$module"
  test -f "$destination/.traefik.yml"
  test -f "$destination/LICENSE"
  test -f "$destination/vendor/modules.txt"
  chmod -R a=rX "$destination"
  installed=$((installed + 1))
done <"$workdir/plugins"
[ "$installed" -gt 0 ] || {
  echo "No plugin imports found" >&2
  exit 1
}
