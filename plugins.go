// Package plugins declares the Traefik plugins bundled into the image.
// The import keeps their dependency graph available to Go and Dependabot;
// Traefik interprets the source at runtime rather than linking this package.
package plugins

import _ "github.com/maxlerebourg/crowdsec-bouncer-traefik-plugin"
