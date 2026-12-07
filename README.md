# flais-traefik

Official Traefik with plugins bundled locally, so startup requires no plugin
downloads. The image preserves the official entrypoint and supports non-root
execution.

## Build and test

Install [mise](https://mise.jdx.dev/) and start Docker, then run:

```sh
mise trust
mise install
mise run check
```

Individual tasks: `mise run build`, `mise run smoke`, `mise run lint`, and
`mise run fmt`. Build without mise using `docker build -t flais-traefik .`.

Smoke tests discover plugins from `plugins.go` and use their bundled manifest's
`testData`. They verify middleware loading and routing without networking, as a
non-root user with a read-only filesystem, and reject missing plugin source.
Plugin-specific enforcement and provider plugins need separate tests.

## Images

Successful main builds publish Linux amd64/arm64 images to
`ghcr.io/novariiks/flais-traefik` with these tags:

- `<traefik-version>-plugins-<hash>`: first 12 SHA-256 hex characters over
  `go.mod` followed by `go.sum`.
- `sha-<full-commit>`: identifies the source revision.

Print the current dependency tag:

```sh
mise exec -- python scripts/image.py tag
```

Dependency tags can move on rebuilds. Pin the published image digest for deployments.

## Updates

Declare plugins in `plugins.go`; pin their versions in `go.mod` and `go.sum`.
The import file keeps Go and Dependabot from removing unused dependencies.

Dependabot proposes weekly Docker, plugin dependency, and GitHub Actions updates.
Workflow actions and their transitive dependencies are pinned in
`.github/workflows/actions.lock`. Run `gh actions-lock` after changing workflows;
Dependabot maintains the corresponding lock entries for action updates.
A separate workflow updates mise tools; it requires permission for GitHub Actions
to create pull requests. Run `mise run tools:update` to update tools locally.
Run `mise run check` before merging.
