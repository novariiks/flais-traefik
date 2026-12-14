FROM golang:1.27.5-alpine@sha256:116c17d8c68fa18fe4d06e6701246279c4640780f2b45d91282fa33b3bc8e3b1 AS plugin
ARG BUILDKIT_SBOM_SCAN_STAGE=true
WORKDIR /build
COPY go.mod go.sum plugins.go ./
COPY scripts/install-plugins.sh scripts/install-plugins.sh
RUN sh scripts/install-plugins.sh

FROM traefik:v3.8.0@sha256:00c9734983e74ae35a1fc18eaee9e9da13f3dde95c4e45b3b8c3b60e0dbd2d17
# Traefik resolves plugins-local relative to its working directory.
WORKDIR /
COPY --from=plugin /plugins-local /plugins-local
