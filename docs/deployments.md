# Deployment inventory and validation record

This file records non-secret deployment facts. Keep passwords, private keys,
authentication tokens, and private configuration files out of the repository.
Examples in the deployment guide use a generic service-account path; substitute
the actual account on each device.

## Hardware validation on 2026-12-20

| Device | Architecture | OS / Python | Sensor evidence | Temperature / humidity channels |
| --- | --- | --- | --- | --- |
| piBasement | ARMv6 (`armv6l`) | Raspbian Trixie / 3.13.5 | Si7021, electronic model ID `0x15`, reset register `0x3A` | 3 / 4 |
| piGarage | ARMv7 (`armv7l`) | Raspbian Trixie / 3.13.5 | HTU21-compatible, reset register `0x02` | 1 / 2 |

Both use bus 1, sensor address `0x40`, and API port 5000. Channel IDs are
per-device configuration, not application defaults to change globally.
piGarage's reset value establishes the supported compatibility path; its exact
sensor model was not independently identified.

The deployments used identical application source, confirmed by checksums of
the package modules, launch scripts, and package metadata. Each installation
passed the then-current 21 automated tests, dependency and shell checks,
Gunicorn configuration validation, real sensor reads, and API access from
another machine. The production database accounts were confirmed to have only
INSERT permission on the readings table.

Both loggers run once per minute. A scheduled invocation completed on piBasement
at 15:57:05 and on piGarage at 16:26:02, in America/New_York time on the date
above. The operator independently confirmed the corresponding live database
entries for each device. Both original installations remain preserved as
`api_original`, alongside the replacement `api` directory. Their backups may
contain legacy embedded credentials and must not be distributed.

The API runs in a detached `axesgarage-api` screen session. It must be restarted
manually after reboot. Cron resumes the sensor logger independently.

piBasement required the documented ARMv6 wheel metadata workaround. piGarage
passed the standard installation without it. Dependency versions were unchanged.

These hardware deployments did not validate Python 3.9. That remains a separate
compatibility target; isolated automated checks do not substitute for physical
hardware validation. See the [deployment guide](deployment.md) for procedures.

## Record future deployments

Use one reviewed source archive on both devices and record:

- Artifact filename and SHA-256, plus source revision when available.
- Whether approved uncommitted changes were included.
- Device, deployment time with timezone, Python version, and architecture.
- Automated-check, sensor, API, and scheduled-recording results.
- Operator confirmation of both readings under the intended channel IDs.
- Backup locations in a private operational record if they contain sensitive
  account or filesystem details.

The initial deployments were transferred as source files, not a single recorded
release archive. No archive checksum is claimed for them. Future records should
identify the actual archive; a shared package version alone cannot distinguish
different working-tree contents. Keep private environment snapshots and
credentials in private operational records, not in this file.
