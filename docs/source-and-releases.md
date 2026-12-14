# Source and release boundary

This repository is documentation and client-side examples for the existing hosted Geonode MCP endpoint. The production server is implemented separately in the private Scraper API backend. Backend code, credentials, deployment configuration and server history are not included here.

The public MCP registry identity is `com.geonode/mcp`, published from this repository's `server.json`. It replaces `io.geonode/scraper`, which the registry now marks as deprecated with a pointer here; that endpoint keeps working for existing installs. Hosted deployment continues through its existing process. Registry publication runs from this repository's `Publish to MCP Registry` workflow; no package registry entry or server artifact is created here.

## Registry version

The running server is the one source of the version. The backend's `MCP_VERSION` is what `initialize` reports, and `server.json` carries the same string. Both move together for each release that changes the tools, their descriptions or the profile fields (title, description, website, icons), not for every deploy. Registry versions are immutable, so any change to `server.json` needs a new version.

To release: deploy the server, set the same version and fields here, then run `python scripts/check_live.py`. It reads the live `serverInfo` from the endpoint in `remotes` and fails unless the version, title, description, website and icons match. Publish only after it passes.

To publish: merge the `server.json` change to `main`, then run the `Publish to MCP Registry` workflow from the Actions tab on `main`. It stops if the version is already in the registry, runs `check_live.py` again, validates `server.json`, logs in with the `geonode.com` DNS key and publishes. The key is the `MCP_PRIVATE_KEY` secret of the `mcp-registry` environment, which only `main` can use; its public half is the `v=MCPv1` TXT record on `geonode.com`.

The example's client version is an identifier for diagnostic requests, not a server or package release. A future bridge or distributable server would need its own design, tests, dependency boundary and release decision.

Guidance is based on the Geonode MCP documentation, the existing anonymous metadata evidence checked 2026-10-21, and the public API schema. Brand artwork and MIT license are reused from Geonode-owned project materials. New example code is included under that license. No third-party implementation was copied.
