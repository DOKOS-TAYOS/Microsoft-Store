# Release license checklist

Apply this checklist locally before publishing or updating any Microsoft Store application. A free Store listing is still a distribution of software; it does not remove third-party license or service obligations.

- [ ] Verify the exact source revision, target architecture, application license and all copyright notices.
- [ ] Resolve the actual production dependency graph, including transitive dependencies, native libraries, embedded web assets, fonts, runtimes, and installation tools. Exclude development-only tools unless they are redistributed.
- [ ] Generate a release-specific SBOM and retain the complete upstream license texts and notices alongside the actual distribution artifacts. Check that the installer contains or exposes these notices.
- [ ] Review copyleft and proprietary components explicitly. For LGPL components, document applicable source/offer, modification and relinking or replacement obligations; ensure Store/package terms do not interfere with required rights. Do not distribute incompatible components or unlicensed assets.
- [ ] Review external service terms, attribution, usage limits and commercial-use rules independently of the application license.
- [ ] Inspect and test the final package, record the results and any unresolved issues, and block publication when compliance cannot be established.

## Application-specific checks

| Application | Additional checks |
| --- | --- |
| RegressionLab and DifferentialLab | Verify Python, Tcl/Tk, NumPy/SciPy native binaries and all packaged licenses for the actual desktop build. |
| PickCounter (if published) | Check OpenCV wheel's third-party licenses and FFmpeg build, including any LGPL source and replacement/relinking requirements. |
| sunny-places (if published) | Display OpenStreetMap and Open-Meteo attribution as applicable; ensure the selected API terms permit the intended use and traffic. |
| Sun-Glare-Aware-Router (if published) | Verify OSM attribution and the terms of each routing, tile and geocoding service; a public demo endpoint is not necessarily suitable for production. |
| Marketing Web Analytics (if published) | Review bundled sql.js/WASM notices, other third-party assets, optional model terms, and authorized data/API usage. |

For references, start with the actual upstream license texts and [OpenStreetMap copyright and attribution](https://www.openstreetmap.org/copyright), [Open-Meteo terms](https://open-meteo.com/en/terms), and [FFmpeg legal information](https://ffmpeg.org/legal.html). Check the current terms at release time.

This checklist is an operational gate, not evidence that any application or installer has already passed it. No new GitHub Actions workflow is required.
