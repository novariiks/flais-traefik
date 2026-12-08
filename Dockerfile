FROM golang:1.25.5-alpine@sha256:ac09a5f469f307e5da71e766b0bd59c9c49ea460a528cc3e6686513d64a6f1fb AS plugin
ARG BUILDKIT_SBOM_SCAN_STAGE=true
WORKDIR /build
COPY go.mod go.sum plugins.go ./
COPY scripts/install-plugins.sh scripts/install-plugins.sh
RUN sh scripts/install-plugins.sh

FROM traefik:v3.8.0@sha256:00c9734983e74ae35a1fc18eaee9e9da13f3dde95c4e45b3b8c3b60e0dbd2d17
# Traefik resolves plugins-local relative to its working directory.
WORKDIR /
COPY --from=plugin /plugins-local /plugins-local
