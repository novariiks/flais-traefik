FROM golang:1.25.5-alpine@sha256:ac09a5f469f307e5da71e766b0bd59c9c49ea460a528cc3e6686513d64a6f1fb AS plugin
ARG BUILDKIT_SBOM_SCAN_STAGE=true
WORKDIR /build
COPY go.mod go.sum plugins.go ./
COPY scripts/install-plugins.sh scripts/install-plugins.sh
RUN sh scripts/install-plugins.sh

FROM traefik:v3.8.1@sha256:e7db1d52872c35deece0a5094549bd49ff8f63f940b88b92b9fc6a48a80c729a
# Traefik resolves plugins-local relative to its working directory.
WORKDIR /
COPY --from=plugin /plugins-local /plugins-local
