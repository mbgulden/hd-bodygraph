# Bridge: MCP engine chart → Gonzih bodygraph SVG

`bridge.py` computes a natal chart via the OpenHumanDesignMCP engine (pyswisseph) and maps it to a `ChartData` JSON, then invokes the Node.js renderer to produce an SVG bodygraph. It accepts a birth-data CLI (single chart), a JSON file (bulk array), or serves an HTTP endpoint. The engine path is configurable via `ENGINE_PATH` (defaults to `/home/ubuntu/work/OpenHumanDesignMCP/hd-mcp-server/src`).

## Sub-features

- `bridge-single-chart` — `--name --year --month --day --hour --minute --location` computes and renders one chart.
- `bridge-json-output` — `--json` prints the `ChartData` JSON to stdout instead of rendering an SVG.
- `bridge-bulk` — `--file input.json` accepts a JSON array of birth data and renders each.
- `bridge-serve` — `--serve --port 8001` starts an HTTP server on the given port.
- `bridge-output-file` — `--output / -o` writes the SVG to a named file.
- `bridge-theme` — `--theme {default,canonical}` selects the render theme (default: `canonical`).

## How to get to it (user POV)

- Single chart from repo root:
  `python3 bridge.py --name "Test" --year 1989 --month 11 --day 29 --hour 9 --minute 0 --location "UTC"`
- JSON instead of SVG:
  `python3 bridge.py --name "Test" --year 1989 --month 11 --day 29 --hour 9 --minute 0 --location "UTC" --json`
- Bulk from a JSON array file:
  `python3 bridge.py --file input.json`
- HTTP server:
  `python3 bridge.py --serve --port 8001`
- Named output file + theme:
  `python3 bridge.py --name "Test" --year 1989 --month 11 --day 29 --hour 9 --minute 0 --location "UTC" --theme canonical --output out.svg`

## Driving it with python

Preconditions:

- Python 3 with `pyswisseph` installed (required by the MCP engine; not pure stdlib).
- The OpenHumanDesignMCP engine is present at the `ENGINE_PATH` location (default `/home/ubuntu/work/OpenHumanDesignMCP/hd-mcp-server/src`).
- The ephemeris data directory is initialized (the script calls `init_ephemeris()` on import — expect a `[ephemeris] Initialized with path: ...` line on stderr).
- Work from the repo root `/home/ubuntu/work/hd-bodygraph`.

- **Help.** Run `python3 bridge.py --help`. Exit 0; usage block lists `--name`, `--year`, `--month`, `--day`, `--hour`, `--minute`, `--location`, `--lat`, `--lon`, `--theme {default,canonical}`, `--output/-o`, `--json`.
- **Single chart, JSON output.** Run `python3 bridge.py --name "Test" --year 1989 --month 11 --day 29 --hour 9 --minute 0 --location "UTC" --json`. Exit 0; stdout is a JSON object containing `defined_centers`, `personality_gates`, `design_gates`, `both_gates`, `channels`.
- **Single chart, SVG output.** Run the same command without `--json`. Exit 0; the SVG is written to the default output path (or stdout, depending on version — check the module's `main()` for the default).
- **Center name normalization.** The engine emits `"Heart"` / `"Solar Plexus"` for centers; the bridge normalizes them to `"Ego"` / `"SolarPlexus"` before passing to the renderer. A chart computed via the bridge should show the canonical center names in the JSON output.
- **Bulk from JSON.** Create a temporary JSON array with one or more birth-data objects, then run `python3 bridge.py --file /tmp/bulk-test.json`. Exit 0; one render per entry.
- **Serve mode.** Run `python3 bridge.py --serve --port 8001 &` in the background, wait for the server to listen, then `curl -s http://localhost:8001/health` (or the endpoint documented in the module). Kill the process after.

## Gotchas

- This is **not** the Python canonical renderer (`renderer/render_bodygraph.py`). `bridge.py` calls the Node.js renderer (via `subprocess` to `render-cli.mjs` or equivalent) to produce the SVG — it is a compute + orchestration layer, not a renderer itself.
- `pyswisseph` is required and is not pure stdlib. If the import fails, the ephemeris path may not be initialized or the package may not be installed. The `[ephemeris] Initialized with path: ...` line on stderr is the success signal.
- `ENGINE_PATH` defaults to `/home/ubuntu/work/OpenHumanDesignMCP/hd-mcp-server/src`. If the engine is in a different location, set the environment variable before running.
- The engine uses `"Heart"` for the Ego center. The bridge's `CENTER_ALIASES` mapping handles this — do not "fix" the alias table without checking the engine's current naming.
- `--theme` only accepts `default` and `canonical` (unlike the library, which supports five presets). A different theme name will be rejected by argparse.
- Serve mode binds a port — always kill the process after testing. Do not leave it running.
