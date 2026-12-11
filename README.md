# SBH Dormitory Wi-Fi QoS and Filtering Prototype

A student-built prototype for the Information Systems Network and Infrastructure course at President University. The project explores a doorway-positioned 5 GHz relay and a Python proxy with bandwidth policies, device access rules, and domain filtering.

> This repository documents a student prototype. It is not an official campus network service. Deploy changes only on networks and devices you are authorized to manage, and follow campus IT policies.

## Project goals

- Improve Wi-Fi usability in a bedroom with a doorway-positioned relay.
- Share a configured bandwidth budget across devices using QoS policies.
- Demonstrate device allow/block rules and domain filtering through an explicit proxy.
- Document a separate long-term network improvement proposal for Campus IT.

## Features

The report describes the following prototype features. Confirm each item against the code before publishing:

- Off, Fixed, and Dynamic bandwidth policies.
- Dynamic allocation using configurable traffic weights.
- Device names and allow/block rules, using MAC addresses when available.
- Category and custom-domain filtering.
- A browser-based control page and activity log.
- Runtime settings saved locally by the program.

## Requirements

- Python 3 (the report says Python 3.13 was used on Windows).
- The report says the prototype uses only the Python standard library. Verify this against the source before publishing.

## Run

From the folder containing the script, run:

```bash
python hotspot_proxy.py
```

If your script has a different name, replace `hotspot_proxy.py` with that exact filename. The report describes an optional port argument, for example:

```bash
python hotspot_proxy.py 9000
```

When the server starts, open the address and port printed by the program. The report describes the default control page as:

```text
http://127.0.0.1:8888/
```

To route another device through the proxy, set its manual proxy host to the computer's local IP address and its port to `8888`. Only traffic configured to use the proxy is handled by this prototype.

## Configuration and privacy

The report describes a configured shared capacity of 6 Mbps and Dynamic weights of 4:3:3. These are project settings, not a measurement or guarantee of available campus bandwidth. Check the source for the current values and change them only where the code supports it.

The program may save local runtime settings. Do not commit generated settings or device-specific files, including (if present) `settings.json`, `access_policy.json`, or `device_names.json`. Review screenshots, logs, and reports before publishing; remove personal names and student IDs, device MAC addresses, private IP addresses, Wi-Fi names, and other details that should not be public.

## Repository contents

Keep this list aligned with the files actually uploaded:

| File | Purpose |
|---|---|
| `hotspot_proxy.py` | Proxy prototype, policies, and control page (rename in this table if the file has another name) |
| `README.md` | Project overview and usage notes |
| `screenshots/` | Optional demonstration images, after privacy review |
| `docs/` | Optional report, after privacy review |

Do not list `app.py`, `index.html`, or `lab.sh` unless those files are included and their purpose has been confirmed.

## Results

The course report records prototype measurements and demonstrations, including RSSI, DNS lookup time, latency, packet loss, and filtering scenarios. Treat those as team-reported results; include them in a public repository only with the corresponding test conditions and evidence, and after removing identifying network details.

## Limitations

- Only traffic explicitly sent through the proxy is controlled; devices can bypass it by changing their proxy settings.
- The proxy's access list controls proxy access, not association with the upstream Wi-Fi network.
- HTTPS filtering can use the requested hostname, but does not decrypt or inspect encrypted page contents.
- Private or randomized MAC addresses can change, which may affect MAC-based rules.
- The relay computer must remain on and connected for the relay and proxy to work.
- A configured bandwidth cap is not a live measurement of the upstream network's capacity.

## Team and course

President University — Faculty of Computer Science, Information Systems Study Program  
Information Systems Network and Infrastructure (Sessions 5 & 6)  
Project: *Improving Campus Wi-Fi Coverage and Throughput*

Add team names or student IDs only if all members agree to publish them.

