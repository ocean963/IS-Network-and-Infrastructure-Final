# SBH Dormitory Wi-Fi QoS and Filtering Prototype

A student-built Python proxy prototype for a network and infrastructure course project. It provides bandwidth policies, device access rules, and domain filtering for traffic sent through the proxy.

## Features

- Bandwidth policies: Off, Fixed, and Dynamic allocation.
- Device access rules based on MAC addresses when available.
- Category and custom-domain filtering.
- Browser-based control page and activity log.
- Uses Python's standard library, if confirmed by the project code.

## Requirements

- Python 3
- No third-party packages required, if confirmed by the project code

## Run

```bash
python hotspot_proxy.py
```

If the program supports a custom port:

```bash
python hotspot_proxy.py 9000
```

Open the control page at `http://127.0.0.1:8888/` on the computer running the program.

To use the proxy from another device, set that device's manual proxy host to the computer's local IP address and its port to `8888`.

## Configuration

Set the shared capacity and other policy defaults in the configuration section of `hotspot_proxy.py`, if supported.

Runtime settings are saved locally. Do not commit generated settings files or files containing device identifiers.

## Repository files

| File | Purpose |
|---|---|
| `hotspot_proxy.py` | Proxy, policy logic, and control page |
| `README.md` | Project overview and usage instructions |
| `screenshots/` | Optional, privacy-reviewed demonstration images |

Add other files to this table only if they are actually included in the repository.

## Limitations

- Only traffic configured to use this proxy is controlled.
- The proxy does not control a device's Wi-Fi association with the campus network.
- HTTPS filtering can use the requested domain name but cannot inspect encrypted page contents.
- MAC-based rules may be affected by private or randomized device addresses.
- A configured bandwidth capacity is a policy setting; it is not a measurement of the network's available capacity.

## Team

President University — Information Systems Study Program  
Information Systems Network and Infrastructure  
Team member details: include only information approved for public release.
