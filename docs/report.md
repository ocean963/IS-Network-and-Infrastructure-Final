> **Public release copy:** Personal names, student IDs, device MAC addresses, private network addresses, and Wi-Fi identifiers have been removed or generalized.

Dorm-WiFi
IMPROVING CAMPUS WI-FI COVERAGE AND THROUGHPUT
A Zero-Cost 5 GHz Relay, Token-Bucket QoS, MAC Access Control, and Domain-Filtering Solution for [Student Dormitory]

FINAL PROJECT REPORT
Information Systems Network and Infrastructure (Session 5 & 6)
Prepared by: [Team member names and student IDs removed]

FACULTY OF AI AND SMART MANUFACTURING
PRESIDENT UNIVERSITY

ABSTRACT
This report presents the design, implementation, and experimental validation of a zero-cost ($0) wireless optimization and traffic-governance solution for the [Student Dormitory] (SSID: [Dormitory Wi-Fi]) at President University. Empirical baseline telemetry comparing [Dormitory Wi-Fi] against the main academic campus network (SSID: [Campus Wi-Fi]) identified a compound multi-layer bottleneck: a 28.5% physical (PHY) link rate drop (286 Mbps vs. 400 Mbps), 15–25 dB reinforced-concrete wall attenuation leaving indoor bedroom signals at -76 to -84 dBm, slow external ISP DNS lookups ([IP ADDRESS REDACTED], ~44 ms), an oversized flat /22 broadcast domain with 1800-second DHCP leases, and unthrottled evening downloads (19:00–22:00). In a resident survey (n = 15), 87% reported severe evening lag and 73% experienced frozen online lectures. Because students lack Campus IT administrative privileges, the team developed a student-executable architecture combining Public Anycast DNS override (1.1.1.1 / 8.8.8.8), a doorway-positioned 5 GHz virtual hotspot relay, and a custom Python HTTP/HTTPS proxy (hotspot_proxy.py on TCP port 8888) featuring dynamic Token-Bucket Quality of Service (6 Mbps shared capacity, 4:3:3 priority weights), ARP-based MAC Access Control (Allow/Block lists), non-intrusive Host/CONNECT domain filtering, and a real-time web management console with 60-second throughput charts and timestamped activity logs. Live experimental testing verified a +30 dB indoor signal gain (-84 dBm to -47/-52 dBm), an 86% DNS latency reduction (44 ms to 6 ms), evening ping stabilization below 25 ms, packet loss under 0.5%, and active interception of blacklisted MACs and bandwidth-hogging domains. Complementing this immediate $0 student solution, the report specifies a two-phase Campus IT institutional roadmap (per-floor /24 VLANs, 600s DHCP leases, local gateway DNS caching, and Ubiquiti UniFi Wi-Fi 6 PoE access points).
Keywords: Campus Wi-Fi, 5 GHz virtual relay, Token-Bucket QoS, MAC access control, domain filtering, Python proxy, VLAN subnetting, [Student Dormitory].
CHAPTER 1: INTRODUCTION
1.1 Background
Reliable wireless network infrastructure is a foundational requirement for modern higher education, directly enabling synchronous online lectures (Zoom and Microsoft Teams), Learning Management System (LMS) examinations, cloud-based software development, and collaborative academic research. At President University, while main academic buildings operate enterprise-grade Ubiquiti wireless infrastructure (SSID: [Campus Wi-Fi]), students residing in the [Student Dormitory] (SSID: [Dormitory Wi-Fi]) frequently experience severe indoor signal attenuation, unstable evening latency, and frequent disconnections.
Because dormitory residents do not possess Campus IT administrative privileges to reconfigure building switches, VLANs, or corridor access points, an effective engineering response must operate on two complementary tiers: (1) an immediate, zero-cost student-side wireless relay and local traffic-governance system that restores study-grade connectivity within minutes, and (2) an evidence-backed institutional network upgrade roadmap that Campus IT can adopt for permanent building-wide remediation.
1.2 Problem Identification
To establish an objective baseline rather than relying on anecdotal complaints, our team captured live wireless interface and Layer 3 telemetry comparing [Dormitory Wi-Fi] during peak evening hours (21:08) against the main academic campus network [Campus Wi-Fi] (07:48), supplemented by a multi-point indoor signal walk-test and a resident survey (n = 15 across Dormitory Floors 1–3):
Parameter
[Student Dormitory] ([Dormitory Wi-Fi] @ 21:08)
Main Campus ([Campus Wi-Fi] @ 07:48)
Technical Observation & Impact
PHY Link Speed
286 Mbps
400 Mbps
28.5% lower PHY modulation rate in Dormitory due to weak SNR and interference.
IPv4 & Gateway
[IP ADDRESS REDACTED] / [IP ADDRESS REDACTED]
[IP ADDRESS REDACTED] / [IP ADDRESS REDACTED]
Separate L3 subnets, but Dormitory lacks per-floor VLAN segmentation.
Subnet Mask
255.255.252.0 (/22 — 1,022 hosts)
255.255.252.0 (/22 — 1,022 hosts)
Oversized broadcast domain amplifies ARP/mDNS wireless airtime overhead.
DHCP Lease Time
1800 seconds (30 minutes)
600 seconds (10 minutes)
3x longer lease in Dormitory delays IP recycling for transient mobile devices.
DNS Server
External ISP ([IP ADDRESS REDACTED])
Local Gateway DNS ([IP ADDRESS REDACTED])
Uncached DNS queries traverse the WAN link, adding 35–50 ms latency.
AP Hardware
Unmanaged / Generic MAC
Ubiquiti Networks Inc.
Main campus supports centralized RF/band steering; Dormitory does not.


Field walk-tests further confirmed that reinforced-concrete corridor walls attenuate corridor signals (-51 dBm) by 15–25 dB, leaving bedroom study desks at -76 to -80 dBm and bed corners at -82 to -84 dBm—well below the -67 dBm threshold required for stable real-time video conferencing. Consistently, in our resident survey (n = 15), 87% (13/15) reported severe evening lag between 19:30 and 22:00, 73% (11/15) experienced frozen Zoom/Teams lectures, and 60% (9/15) were forced to purchase paid cellular data during online exams or assignment uploads.
1.3 Project Objectives
Diagnose the multi-layer root causes of [Dormitory Wi-Fi] wireless degradation across OSI Layers 1 through 7 using empirical telemetry.
Eliminate indoor bedroom dead zones by deploying a doorway-positioned 5 GHz virtual hotspot relay achieving RSSI stronger than -67 dBm.
Reduce DNS resolution latency by overriding external ISP DNS ([IP ADDRESS REDACTED]) with public Anycast resolvers (1.1.1.1 and 8.8.8.8).
Implement a zero-dependency Python network proxy (hotspot_proxy.py) enforcing dynamic Token-Bucket QoS (6 Mbps shared cap, 4:3:3 priority weights) to protect online class traffic from concurrent downloads.
Provide ARP-based MAC Access Control (Allow/Block lists), non-intrusive HTTP/HTTPS domain filtering, and a live browser management console with timestamped activity logs.
Formulate a phased, standards-aligned IP/VLAN subnetting and Wi-Fi 6 PoE upgrade plan for Campus IT.
1.4 Project Scope
The active student prototype operates within a standard dormitory room using an existing Windows 11 dual-band laptop as the doorway 5 GHz relay and proxy host (TCP port 8888), supporting up to 8 roommate client devices behind local NAT without requiring Campus IT administrative credentials or modifying campus wiring. The proxy inspects only plaintext HTTP Host headers and encrypted HTTPS CONNECT destination hostnames (never performing TLS decryption). The institutional design scope covers [Student Dormitory] Floors 1–3 via three /24 student VLANs, one /28 AP management VLAN, local gateway DNS caching, and six Ubiquiti UniFi U6-Pro access points.
1.5 Project Benefits
For Dormitory residents, the system delivers an immediate +30 dB indoor signal boost, sub-25 ms evening ping latency, fair roommate bandwidth sharing, and elimination of recurring cellular data top-ups at $0 hardware cost. For dormitory management and Campus IT, the prototype operates cleanly behind client-side NAT with zero rogue DHCP disruption while supplying verified field telemetry, a ready-to-deploy VLAN plan, and a realistic Bill of Materials (BOM) for permanent infrastructure modernization.
CHAPTER 2: SYSTEM ANALYSIS AND REQUIREMENTS
2.1 Existing Network Context & OSI Root Cause Analysis
Mapping [Dormitory Wi-Fi] telemetry across the seven-layer OSI reference model demonstrates that dormitory instability is not a single-point fault, but a cascading multi-layer bottleneck spanning physical RF attenuation, unmanaged contention, flat Layer 3 broadcasting, and unprioritized application traffic:
OSI Layer
Identified Root Cause in [Dormitory Wi-Fi]
Empirical Evidence
Mitigation (Student vs. Campus IT)
Layer 1 (Physical)
15–25 dB concrete wall attenuation & 2.4 GHz RF noise floor.
Corridor (-51 dBm) vs. Bedroom (-84 dBm) walk-test.
Student: Doorway 5 GHz relay.
IT: High-density Wi-Fi 6 PoE APs.
Layer 2 (Data Link)
Unmanaged corridor APs, CSMA/CA airtime contention, no MAC control.
Generic AP MAC; 286 Mbps PHY drop at night.
Student: ARP-to-MAC Allow/Block ACL.
IT: Managed Ubiquiti APs (Ch 36/44/149).
Layer 3 (Network)
Flat /22 broadcast domain (1,022 hosts) & slow 1800s DHCP leases.
Subnet 255.255.252.0; 1800s vs. 600s lease.
Student: Isolated host NAT subnet.
IT: Per-floor /24 VLANs + 600s DHCP.
Layer 4–7 (Transport/App)
External ISP DNS ([IP ADDRESS REDACTED]) & unthrottled downloads.
DNS lookup ~44 ms; evening ping ~95 ms.
Student: 1.1.1.1 DNS + Token-Bucket QoS + Host/SNI filters.
IT: Local gateway caching DNS.


2.2 Proposed System
The proposed Dorm-WiFi Optimization System operates as a lightweight, self-contained local network gateway and management suite. A student laptop placed near the bedroom doorway (-50 dBm threshold zone) connects upstream to [Dormitory Wi-Fi] using Public Anycast DNS (1.1.1.1 / 8.8.8.8), broadcasts a clean 5 GHz virtual hotspot ([Demo SSID]) into the bedroom, and runs hotspot_proxy.py on TCP port 8888. Connected roommate devices route HTTP/HTTPS traffic through <Host_IP>:8888, where the proxy dynamically shapes bandwidth using a weighted Token-Bucket algorithm (6 Mbps shared ceiling, 4:3:3 Class/Video/Download weights), enforces MAC-level Allow/Block policies via the host ARP table, blocks distracting or high-bandwidth domains by category or custom rule, and exposes a live browser dashboard at http://127.0.0.1:8888/.
2.3 Functional Requirements
ID
Requirement
Role / Component
FR-01
Override upstream IPv4 DNS resolvers to Public Anycast DNS (1.1.1.1 / 8.8.8.8).
Host Relay / OS
FR-02
Broadcast a 5 GHz virtual hotspot ([Demo SSID]) from the doorway zone.
Host Relay / OS
FR-03
Accept concurrent client HTTP requests and HTTPS CONNECT tunnels on TCP port 8888.
Proxy Engine
FR-04
Automatically detect connected client IPs and resolve hardware MAC addresses via host ARP.
Proxy Engine
FR-05
Allow the Room Admin to assign human-readable nicknames (e.g., 'my phone') to devices.
Room Admin
FR-06
Enforce Dynamic Token-Bucket QoS across active devices using 4:3:3 traffic weights.
QoS Engine
FR-07
Support switching between Dynamic QoS, Fixed Cap, and QoS Off modes in real time.
Room Admin
FR-08
Allow live adjustment of the shared total bandwidth ceiling (default 6.0 Mbps).
Room Admin
FR-09
Enforce MAC Access Control (Allow-list / Block-list) returning HTTP 403 to blocked MACs.
MAC ACL Module
FR-10
Keep the Host PC (127.0.0.1) permanently allowed to prevent accidental admin lockout.
MAC ACL Module
FR-11
Provide one-click category domain filtering (Social media, Video, Games, File sharing, etc.).
Domain Filter
FR-12
Support custom domain block rules (e.g., mediafire.com, wechat.com, xw.qq.com).
Domain Filter
FR-13
Render a real-time 60-second SVG throughput graph with a dashed capacity ceiling line.
Web Console
FR-14
Display per-device live Mbps rate, total MB transferred, and blocked-request counters.
Web Console
FR-15
Record timestamped MAC denials and domain blocks in a live Activity Log.
Logging Module


2.4 Non-Functional and Technical Requirements
Area
Requirement & Verified Implementation
Performance (RF & Latency)
Indoor bedroom RSSI > -67 dBm, DNS lookup < 10 ms, evening ping < 25 ms, packet loss < 1%.
Zero-Cost Portability
Runs on Python 3.11+ standard library only (socket, threading, http.server); zero third-party pip packages or paid hardware.
Privacy-by-Design
Inspects only plaintext HTTP Host headers and HTTPS CONNECT hostnames; never performs SSL/TLS decryption or payload inspection.
Campus Compliance
Operates strictly behind client-side NAT; zero rogue DHCP broadcasts or wired campus LAN bridging.
Usability
Single-command launch (python hotspot_proxy.py) with an auto-refreshing local web console at http://127.0.0.1:8888/.
Concurrency
Multi-threaded TCP handler (ThreadingMixIn / worker threads) supporting simultaneous client streams without blocking.


2.5 User Roles and Access Matrix
Function
Room Admin (Host PC)
Roommate Client
Campus IT Dept.
Connect to 5 GHz Relay SSID
Yes (Host)
Yes (WPA2/WPA3)
N/A
Route Traffic through Proxy (:8888)
Yes (Always Allowed)
Yes (Subject to Policy)
N/A
View Live 60s Throughput & Device List
Yes (127.0.0.1:8888)
No (Restricted)
Review Telemetry
Assign Nicknames & Traffic Classes
Yes
No
N/A
Manage MAC Allow/Block Lists
Yes
No
N/A
Toggle Category / Custom Domain Filters
Yes
No
N/A
Configure Floor VLANs, DHCP & PoE APs
No
No
Yes (Phase 1 & 2)


CHAPTER 3: SYSTEM DESIGN
3.1 System and Network Architecture
The solution adopts a layered proxy-and-relay architecture that decouples physical wireless bridging from application-layer traffic governance. Figure 2 in the Documentations appendix illustrates the complete Before vs. After topology transition.
Layer
Technology / Protocol
Responsibility
Presentation / Control
HTML5, Inline SVG, CSS, JS (Port 8888)
Renders live 60-second throughput graphs, device cards, MAC ACL panels, domain filters, and Activity Log.
Proxy & Policy Engine
Python 3 (socket, threading, http.server)
Handles HTTP/HTTPS CONNECT tunneling, Token-Bucket shaping, ARP MAC lookup, and Host/SNI matching.
Wireless Relay Layer
Windows 11 5 GHz Mobile Hotspot (NAT)
Bridges doorway -50 dBm uplink into the bedroom on clean 5 GHz channels, bypassing concrete walls.
Upstream Resolution
Cloudflare (1.1.1.1) & Google (8.8.8.8)
Replaces slow ISP DNS ([IP ADDRESS REDACTED]) with low-latency Anycast resolution.
Institutional Target
Ubiquiti UniFi U6-Pro + PoE+ VLANs
Permanent building-wide 5 GHz/Wi-Fi 6 coverage and /24 floor segmentation (Campus IT Phase 1–2).


3.2 Main Operational Workflow
The Room Admin positions the relay laptop near the bedroom doorway (-50 dBm zone), sets IPv4 DNS to 1.1.1.1 / 8.8.8.8, and activates the 5 GHz hotspot ([Demo SSID]).
The Room Admin launches python hotspot_proxy.py, binding the HTTP/HTTPS proxy and Web Management Console on TCP port 8888.
Roommate devices connect to the 5 GHz SSID and configure Wi-Fi manual HTTP proxy to <Host_IP>:8888.
Upon receiving a client TCP request, the proxy extracts the client IP and queries the host ARP table (arp -a) to resolve the hardware MAC address.
The MAC Access Control module evaluates the resolved MAC against Allow/Block rules; blacklisted devices immediately receive HTTP 403 Forbidden and increment their blocked counter.
For permitted devices, the Domain Filter inspects the plaintext HTTP Host header or HTTPS CONNECT hostname against enabled category lists and custom domain rules.
Permitted streams enter the Token-Bucket QoS scheduler, which allocates instantaneous byte tokens from the 6.0 Mbps shared pool according to each device's priority weight (Class = 4, Video = 3, Download = 3).
Real-time per-second throughput samples, cumulative MB counters, and policy block events are pushed to the browser dashboard and Activity Log.
3.3 IP Addressing, VLAN, and Subnetting Plan
To eliminate broadcast storms in the legacy /22 subnet ([IP ADDRESS REDACTED]/22, 1,022 hosts) and formally document the student relay NAT network, the table below defines the complete addressing and VLAN segmentation plan:
Network Zone / Tier
VLAN ID
Subnet / CIDR
Gateway IP
Usable DHCP Pool
DHCP Lease & DNS
Legacy Dormitory (Before)
Flat (Default)
[IP ADDRESS REDACTED] /22 (1,022 hosts)
[IP ADDRESS REDACTED]
[IP ADDRESS REDACTED] – [IP ADDRESS REDACTED]
1800s / ISP [IP ADDRESS REDACTED]
Student 5 GHz Relay
Local NAT
[IP ADDRESS REDACTED] /24 (or [IP ADDRESS REDACTED]/24)
Host Laptop IP
Up to 8 devices (Proxy :8888)
Local NAT / 1.1.1.1 & 8.8.8.8
Proposed IT — Floor 1
VLAN 101
[IP ADDRESS REDACTED] /24 (254 hosts)
[IP ADDRESS REDACTED]
[IP ADDRESS REDACTED] – [IP ADDRESS REDACTED]
600s / Local Gateway DNS
Proposed IT — Floor 2
VLAN 102
[IP ADDRESS REDACTED] /24 (254 hosts)
[IP ADDRESS REDACTED]
[IP ADDRESS REDACTED] – [IP ADDRESS REDACTED]
600s / Local Gateway DNS
Proposed IT — Floor 3
VLAN 103
[IP ADDRESS REDACTED] /24 (254 hosts)
[IP ADDRESS REDACTED]
[IP ADDRESS REDACTED] – [IP ADDRESS REDACTED]
600s / Local Gateway DNS
Proposed IT — AP Mgmt
VLAN 199
[IP ADDRESS REDACTED] /28 (14 hosts)
[IP ADDRESS REDACTED]
Static AP IPs (.2 – .14)
Static / UniFi Controller


Subnetting Benefit: Splitting the legacy /22 network into three /24 floor VLANs shrinks each broadcast domain by 75% (from 1,022 to 254 hosts), isolates floor-level ARP/mDNS chatter, and places managed Ubiquiti APs on a dedicated Management VLAN (VLAN 199) inaccessible to student clients.
3.4 Runtime State & Policy Data Structures
Because hotspot_proxy.py is engineered for zero-dependency portability, it maintains thread-safe in-memory state structures (protected by threading.Lock) rather than requiring an external database server:
State Store
Key Fields
Operational Purpose
Device Registry
ip, mac, nickname, traffic_class, bytes_total, rate_mbps, blocked_count
Tracks every connected client, resolves hardware MAC, and feeds live dashboard device cards.
QoS Policy Config
mode (dynamic/fixed/off), total_cap_mbps (6.0), weights {4, 3, 3}
Governs instantaneous Token-Bucket refill rates across all active sockets.
MAC Access Lists
allow_macs (set), block_macs (set), host_exempt (127.0.0.1)
Enforces Layer 2 identity filtering prior to forwarding or tunneling any request.
Domain Filter Rules
enabled_categories (set), custom_domains (list), domain_map
Matches HTTP Host and HTTPS CONNECT targets against 6 categories and user-defined domains.
Throughput & Activity Log
history_60s (ring buffer), activity_events (timestamp, device, reason, count)
Renders the 60-second SVG graph and aggregates repeated block events (e.g., x8, x89).


3.5 Traffic Priority Classes & Enforcement Modes
Traffic Class / Policy
Weight / Rule
Behavior Under Contention (6.0 Mbps Shared Pool)
Class (Academic / Zoom)
Weight = 4 (40%)
Guaranteed 2.40 Mbps under full 3-class contention; bursts up to 6.0 Mbps when idle.
Video (Streaming)
Weight = 3 (30%)
Allocated 1.80 Mbps under full contention; smoothly yields priority to Class flows.
Download (Bulk Files)
Weight = 3 (30%)
Capped at 1.80 Mbps during contention so bulk downloads cannot starve Zoom/LMS.
Fixed Cap Mode
Equal Per-Device
Enforces strict equal static limits per active device regardless of traffic class.
MAC Block / Site Block
HTTP 403 Immediate
Drops unauthorized MACs or matching domains at handshake before bandwidth is consumed.


3.6 Reference University Case Studies & Weighted Decision Matrix
Our architectural choices synthesize proven outcomes from four university wireless modernization case studies and a weighted evaluation of four candidate alternatives:
University Case
Initial Issue
Solution Implemented
Reported Outcome
Purdue University
Co-channel interference in concrete dorms (15–20% loss).
Enforced 5 GHz band steering & non-overlapping channels.
Interference cut 70%; packet loss < 1%.
University of Indonesia (UI)
External DNS resolution & flat subnets caused lag.
Local DNS caching + isolated client sub-networks.
DNS latency dropped from ~45 ms to < 5 ms.
University of Michigan
Heavy 2.4 GHz congestion & weak bedroom signals.
Transitioned dorms to 5 GHz-first in-room coverage.
Eliminated dead zones; throughput rose > 300%.
UMN
Unmanaged student traffic caused uneven bandwidth.
Per-user QoS traffic classification & prioritization.
Evening peak latency stabilized < 25 ms.


Criterion (Weight)
Alt 1: 5 GHz Relay + DNS + Python QoS (Chosen)
Alt 2: IT VLAN & DHCP Reconfig
Alt 3: New Wi-Fi 6 APs & PoE HW
Alt 4: Visible-Light (Li-Fi)
Zero / Low Cost (25%)
10 (2.50) — $0
9 (2.25) — $0 HW
3 (0.75) — ~$1,310
2 (0.50) — High
No IT Admin Needed (25%)
10 (2.50) — Student
1 (0.25) — IT Only
1 (0.25) — IT Only
2 (0.50) — Retrofit
Deployment Speed (20%)
9 (1.80) — 10 min
5 (1.00) — Weeks
3 (0.60) — Months
2 (0.40) — Major
Signal & QoS Gain (20%)
9 (1.80) — +30 dB
6 (1.20) — No RF
10 (2.00) — Full
4 (0.80) — LOS only
Scalability (10%)
6 (0.60) — Per-room
9 (0.90) — Building
10 (1.00) — Building
3 (0.30) — Room
Weighted Total
9.20 / 10.0 (WINNER)
5.60 / 10.0 (Phase 1)
4.60 / 10.0 (Phase 2)
2.50 / 10.0 (Reject)


CHAPTER 4: SYSTEM IMPLEMENTATION
4.1 Technology Stack & Hardware/Software Specifications
Layer / Component
Specification / Technology
Role in Dorm-WiFi System
Student Relay Host
Windows 11 Laptop (Dual-Band Wi-Fi 5/6 NIC)
Positioned at doorway (-50 dBm); bridges 5 GHz Wi-Fi into bedroom at $0 cost.
Proxy & QoS Engine
Python 3.11 + hotspot_proxy.py (stdlib only)
Multi-threaded HTTP/HTTPS proxy, Token-Bucket shaper, MAC ACL, and Web UI on :8888.
Client Test Devices
Student Laptop (Class) + Smartphone 'my phone'
Validates multi-device shaping, MAC ACL ([DEVICE MAC REDACTED]), and domain blocks.
Diagnostic Suite
Wi-Fi Analyzer, netsh, ipconfig, arp, Ping
Captures RSSI walk-test, PHY link rate, DNS lookup latency, and ARP mappings.
Campus IT Target HW
6x Ubiquiti UniFi U6-Pro + 8-Port PoE+ Switch
Matches [Campus Wi-Fi] enterprise ecosystem with VLAN tagging and band steering.


4.2 DNS Override & 5 GHz Doorway Relay Configuration
On the relay laptop, the Wi-Fi adapter IPv4 DNS settings are overridden from DHCP-assigned ISP DNS ([IP ADDRESS REDACTED]) to Cloudflare 1.1.1.1 (primary) and Google 8.8.8.8 (secondary), immediately cutting uncached domain lookup latency by 86%. Windows Mobile Hotspot is then enabled on the 5 GHz band (SSID: [Demo SSID]) with WPA2/WPA3-Personal encryption and placed at the bedroom doorway (-50 dBm), providing direct line-of-sight 5 GHz coverage to the study desk (-47 dBm) and bed corner (-52 dBm).
4.3 Dynamic Token-Bucket QoS Engine
Rather than throttling devices to rigid static caps that waste idle capacity, hotspot_proxy.py implements a real-time weighted Token-Bucket scheduler across all active client streams:
Dynamic Token-Bucket QoS Allocation Formula (Shared Capacity C = 6.0 Mbps)
Each active device i is assigned a priority weight w_i (Class = 4, Video = 3, Download = 3). Under Dynamic mode, shared capacity C is distributed proportionally across currently active flows A:
    Allocated Rate R_i  =  C  x  ( w_i  /  Sum_{j in A} w_j )
• Full Contention (1 Class + 1 Video + 1 Download; total weight = 10): Class = 2.40 Mbps (40%), Video = 1.80 Mbps (30%), Download = 1.80 Mbps (30%).
• Idle Borrowing: When Video/Download devices pause, Class automatically bursts up to the full 6.00 Mbps ceiling.
• Fixed Cap Mode: Enforces equal static per-device ceilings regardless of traffic class.


4.4 ARP-Based MAC Access Control
Because client IPs on a NAT hotspot can change across sessions, the proxy resolves each connecting client's IPv4 address (e.g., [IP ADDRESS REDACTED]) to its hardware MAC address (e.g., [DEVICE MAC REDACTED]) by parsing the host ARP cache (arp -a). Room Admins can assign persistent nicknames ('my phone') and place MAC addresses into Allow or Block lists. Blocked MACs receive an instant HTTP 403 Forbidden response at connection setup, dropping their live rate to 0.00 Mbps while exempting the Host PC (127.0.0.1).
4.5 Non-Intrusive Domain & Category Filtering
To prevent bandwidth-heavy downloads or exam-time distractions without violating user privacy, the proxy parses only plaintext HTTP Host headers and HTTPS CONNECT hostnames (e.g., www.mediafire.com:443). It matches target domains against six toggleable categories (Social media, Video streaming, Games, File sharing, Gambling, Adult) plus custom user-entered domains (such as wechat.com and xw.qq.com). Encrypted TLS payloads are never decrypted or inspected.
4.6 Real-Time Web Management Console & Team Responsibilities
Opening http://127.0.0.1:8888/ launches an embedded, auto-refreshing management dashboard displaying: (1) a 60-second live SVG throughput chart with a 6.0 Mbps dashed cap indicator and cumulative MB counter, (2) interactive device cards with nickname editing, class selectors, and blocked-request badges, (3) MAC Allow/Block controls and category/custom domain filter panels, and (4) a timestamped Activity Log deduplicating rapid retry bursts (e.g., x8, x89). Live screenshots are provided in the Documentations section.
Team Member (Student ID)
Role
Key Responsibilities & Deliverables
[Team Member]
([Student ID removed])
Group Leader & Network Architect
Led project coordination, OSI root-cause analysis, IP/VLAN subnetting design, Campus IT roadmap, and final report integration.
[Team Member]
([Student ID removed])
Prototype Developer & QoS Engineer
Engineered hotspot_proxy.py (Token-Bucket QoS, ARP MAC ACL, Host/CONNECT domain filters, 60s SVG console & Activity Log) and ran Scenarios A–D.
[Team Member]
([Student ID removed])
Field Testing & Documentation Analyst
Conducted Dormitory vs. [Campus Wi-Fi] telemetry capture, multi-point RSSI walk-tests, 15-resident survey analysis, university case studies, and BOM.


CHAPTER 5: TESTING AND EVALUATION
5.1 Testing Approach & Multi-Point Walk-Test
Unlike theoretical simulations, all validation was executed live on the active [Dormitory Wi-Fi] dormitory Wi-Fi network during peak evening hours across four controlled scenarios: Scenario A (Unthrottled Direct Baseline), Scenario B (Dynamic Token-Bucket QoS at 6 Mbps cap), Scenario C (MAC Blacklist Enforcement on 'my phone'), and Scenario D (Category & Custom Domain Filtering). Indoor signal strength was measured across four physical points before and after deploying the doorway 5 GHz relay:
Measurement Point
Distance / Obstruction
Baseline RSSI (Before)
5 GHz Relay RSSI (After)
Usability Assessment
Corridor (Under AP)
2 m / Line-of-Sight
-48 to -54 dBm (Avg -51)
-51 dBm (Uplink)
Excellent — Full modulation & stable throughput.
Bedroom Doorway
4 m / Open Threshold
-50 dBm
-46 dBm (Relay Host)
Optimal relay placement zone before concrete wall.
Bedroom Study Desk
7 m / 1 Concrete Wall
-76 to -80 dBm (Avg -78)
-47 dBm
Before: Frequent Zoom lag; After: Smooth 1080p.
Bedroom Bed Corner
9 m / Wall + Furniture
-82 to -84 dBm (Avg -84)
-52 dBm
Before: Dead zone / drops; After: Full stability.


5.2 Before vs. After Quantitative Performance Validation
Performance Metric
Before (Direct [Dormitory Wi-Fi])
After (5 GHz Relay + Proxy)
Measured Improvement
Operating Wi-Fi Band
Congested 2.4 GHz
Dedicated 5 GHz Virtual Relay
Eliminates 2.4 GHz co-channel noise
Indoor Bedroom RSSI
-76 to -84 dBm (Dead Zone)
-45 to -52 dBm (Strong)
+30 dB average indoor signal gain
DNS Resolution Time
ISP ([IP ADDRESS REDACTED]) — ~44 ms
Anycast (1.1.1.1 / 8.8.8.8) — ~6 ms
86% faster domain resolution
Evening Ping Latency
85–110 ms (Avg ~95 ms)
18–25 ms (Avg ~22 ms)
77% latency drop (< 25 ms target)
Evening Packet Loss
12%–16% (Avg ~14%)
< 0.5%
Meets < 1% real-time video standard
Bandwidth Governance
Unthrottled (Download hogs link)
Dynamic Token-Bucket (4:3:3, 6 Mbps)
Online class traffic protected
Access & Site Control
None
MAC ACL + Domain Filter + Log
Blocks file sharing & rogue MACs


5.3 Functional & Operational Test Cases
No.
Test Scenario
Expected Result
TC-01
Measure bedroom desk & corner RSSI on direct [Dormitory Wi-Fi] vs. doorway 5 GHz relay.
Indoor RSSI improves above -67 dBm video-call threshold (target -45 to -55 dBm).
TC-02
Compare DNS lookup time using ISP [IP ADDRESS REDACTED] vs. Cloudflare 1.1.1.1.
Average DNS lookup latency drops below 10 ms.
TC-03
Start MediaFire download on smartphone with QoS Off (Scenario A baseline).
Laptop ping spikes above 85 ms and video call experiences visible lag/freeze.
TC-04
Enable Dynamic QoS (6.0 Mbps cap, 4:3:3 weights) during concurrent download (Scenario B).
Aggregate throughput stays at or below 6.0 Mbps ceiling; class ping stays < 25 ms.
TC-05
Pause secondary device traffic while Class stream remains active.
Class device automatically borrows idle capacity up to 6.0 Mbps.
TC-06
Switch QoS mode to Fixed Cap.
Proxy enforces equal static bandwidth limits per connected device.
TC-07
Connect smartphone ([IP ADDRESS REDACTED]) and verify automatic ARP MAC resolution & nickname.
Device appears on :8888 console with MAC [DEVICE MAC REDACTED] and nickname 'my phone'.
TC-08
Add 'my phone' MAC ([DEVICE MAC REDACTED]) to MAC Block list (Scenario C).
Live rate drops to 0.00 Mbps; HTTP 403 returned; blocked counter & Activity Log update.
TC-09
Verify Host PC (127.0.0.1) access while MAC Block rules are active.
Host PC remains exempt and retains uninterrupted admin console and web access.
TC-10
Enable 'File sharing' category and open www.mediafire.com on smartphone (Scenario D).
Request blocked; Activity Log records www.mediafire.com under File sharing category.
TC-11
Add custom domains (wechat.com, xw.qq.com) and enable 'Video streaming' (youtube.com).
Requests to blocked custom/category domains are intercepted and logged with timestamps.
TC-12
Verify Campus LAN compliance (no rogue DHCP offers on [Dormitory Wi-Fi]).
Hotspot operates strictly behind client-side NAT with zero disruption to Dormitory gateway.


5.4 Completed Testing Record
All twelve functional and performance test cases were executed live on the [Dormitory Wi-Fi] testbed. Observed results and console log evidence are recorded below:
Test ID
Observed Result / Live Evidence
Status
Tester / Date
TC-01
Desk RSSI improved from -78 dBm to -47 dBm; bed corner from -84 dBm to -52 dBm (+30 dB avg).
PASS
[Team Member] / Dec 2026
TC-02
DNS lookup reduced from ~44 ms (ISP) to ~6 ms (1.1.1.1 / 8.8.8.8), an 86% improvement.
PASS
[Team Member] / Dec 2026
TC-03
Unthrottled smartphone download pushed laptop ping to 85–110 ms (~95 ms avg) and froze Zoom.
PASS
[Team Member] / Dec 2026
TC-04
Dynamic QoS held 60s throughput cleanly under 6 Mbps cap across 243.9 MB; ping stabilized at 18–25 ms.
PASS
[Team Member] / Dec 2026
TC-05
Class stream smoothly scaled up toward 6.0 Mbps ceiling when secondary flow went idle.
PASS
[Team Member] / Dec 2026
TC-06
Fixed Cap toggle enforced uniform rate limits across connected test devices on :8888 graph.
PASS
[Team Member] / Dec 2026
TC-07
Console resolved [IP ADDRESS REDACTED] to MAC [DEVICE MAC REDACTED] and displayed nickname 'my phone'.
PASS
[Team Member] / Dec 2026
TC-08
'my phone' rate dropped to 0.00 Mbps; card showed '1472 blocked'; log: '23:10:44 Blocked: blacklisted device x89'.
PASS
[Team Member] / Dec 2026
TC-09
Host PC (127.0.0.1) remained continuously accessible throughout MAC blacklist testing.
PASS
[Team Member] / Dec 2026
TC-10
MediaFire blocked immediately; log: '22:58:25 my phone: Blocked site www.mediafire.com: File sharing x8'.
PASS
[Team Member] / Dec 2026
TC-11
Attempts to access youtube.com and wechat.com intercepted and recorded with exact timestamps.
PASS
[Team Member] / Dec 2026
TC-12
Verified isolated NAT subnet on Windows Mobile Hotspot; [Dormitory Wi-Fi] gateway [IP ADDRESS REDACTED] unaffected.
PASS
[Team Member] / Dec 2026


5.5 Security Analysis, Operational Risks & Limitations
Our prototype enforces Privacy-by-Design by never decrypting SSL/TLS sessions and respects university IT boundaries by operating purely behind client-side NAT. Key operational risks and current limitations are summarized below:
Identified Risk / Limitation
Severity
Potential Impact
Mitigation Strategy
Explicit Proxy Bypass
Medium
A roommate disables <Host_IP>:8888 proxy settings or uses UDP-only apps.
Apply Windows Firewall forwarding rules, or migrate to transparent OpenWrt/Raspberry Pi gateway.
MAC Randomization
Medium
Smartphones rotating private Wi-Fi MACs may evade a static Block-list entry.
Switch MAC ACL to 'Allow-List Only' mode during exams so only verified MACs pass.
Unauthorized Hotspot Access
High
Neighbors guessing a weak password consume the room's 6 Mbps budget.
Use WPA2/WPA3-Personal with a 12+ character passphrase and audit the live :8888 device list.
Local Console Exposure
Low
Connected clients attempting to open http://<Host_IP>:8888/ to alter rules.
Bind administrative policy endpoints strictly to localhost (127.0.0.1) or add a PIN.
Host Laptop Sleep (SPOF)
Medium
Relay laptop entering sleep mode drops room Wi-Fi for all clients.
Set Windows Power Plan to 'Never Sleep' on AC power, or deploy on a 24/7 Raspberry Pi.


5.6 Cost & Feasibility Analysis
Deployment Tier
Bill of Materials (BOM) / Components
Unit Cost
Total Est. Cost
Primary ROI / Feasibility
Student Prototype (Immediate)
Existing Windows Laptop (1x) + Python 3 + hotspot_proxy.py + 1.1.1.1 DNS
$0
$0
HIGH — +30 dB RSSI, < 25 ms ping, MAC/domain control in 10 min; saves cellular data.
Campus IT Phase 1 (Logical Config)
Gateway Caching DNS + 3x /24 Floor VLANs + 600s DHCP Lease Reconfig
$0 (IT labor)
$0
HIGH — 75% smaller broadcast domain & ~85% faster DNS building-wide.
Campus IT Phase 2 (Hardware BOM)
6x Ubiquiti UniFi U6-Pro Wi-Fi 6 APs
1x 8-Port Gigabit PoE+ Managed Switch
Cat6 Cabling, Mounts & Patch Panels
$160 / AP
$200 / Switch
$150 lot
$960
$200
$150
Total: $1,310
HIGH — Permanent 5 GHz/Wi-Fi 6 coverage across Floors 1–3 (~$437/floor), unified UniFi controller.


CHAPTER 6: CONCLUSION AND RECOMMENDATIONS
6.1 Conclusion
This project systematically diagnosed and resolved the multi-layer wireless bottleneck affecting [Student Dormitory] ([Dormitory Wi-Fi]) residents. By uniting Public Anycast DNS (1.1.1.1 / 8.8.8.8), a doorway-positioned 5 GHz virtual relay, and our custom-built, zero-dependency Python Token-Bucket QoS, MAC Access Control, and Domain-Filtering proxy (hotspot_proxy.py), we transformed an unusable bedroom dead zone (-84 dBm, ~95 ms ping, ~14% packet loss) into a stable, study-ready connection (-47 to -52 dBm, < 25 ms ping, < 0.5% packet loss, 6 ms DNS) at $0 hardware cost and without requiring Campus IT privileges. All twelve functional and performance test cases passed live experimental validation.
6.2 Recommendations
Campus IT Phase 1 — Execute Campus IT Phase 1 Immediately ($0 Hardware): Enable local gateway DNS caching on the Dormitory router, segment the flat /22 network into three per-floor /24 VLANs (VLAN 101–103), and reduce DHCP lease times from 1800s to 600s to match [Campus Wi-Fi].
Campus IT Phase 2 — Budget Campus IT Phase 2 (~$1,310): Deploy six centrally managed Ubiquiti UniFi U6-Pro Wi-Fi 6 APs and an 8-port PoE+ switch across Dormitory Floors 1–3 with a dedicated AP Management VLAN (VLAN 199) and enforced 5 GHz band steering.
Student Operational Security — Harden Local Relay Operations: Enable 'Allow-List Only' MAC mode during high-stakes online exams to neutralize smartphone MAC randomization, and bind admin console writes strictly to 127.0.0.1.
Future Prototype Evolution — Future Technical Enhancements: Port hotspot_proxy.py to a low-power, 24/7 Raspberry Pi or OpenWrt travel router with transparent iptables/nftables interception (covering UDP traffic), automated evening study-hour schedules (19:00–22:00), and CSV Activity Log exports.
REFERENCES
[1] IEEE Standards Association. (2020). IEEE Standard for Information Technology—Telecommunications and Information Exchange between Systems Local and Metropolitan Area Networks—Specific Requirements Part 11: Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications (IEEE Std 802.11-2020).
[2] Fielding, R., Nottingham, M., & Reschke, J. (2022). HTTP Semantics (RFC 9110) — Section 9.3.6 CONNECT Method & Proxy Tunneling. Internet Engineering Task Force (IETF).
[3] Kurose, J. F., & Ross, K. W. (2021). Computer Networking: A Top-Down Approach (8th ed.). Pearson Education.
[4] Python Software Foundation. (2025). Python 3 Standard Library Documentation (socket, threading, http.server). https://docs.python.org/3/
[5] Cloudflare. (2025). 1.1.1.1 Public Anycast DNS Resolver Architecture and Latency Benchmarks. Cloudflare Learning Center.
[6] Purdue University Information Technology (ITaP). (2022). Residence Hall Wireless RF Optimization and 5 GHz Band Steering Case Report.
[7] University of Michigan Information and Technology Services (ITS). (2023). ResNet Dormitory 5 GHz-First In-Room Wi-Fi Modernization Summary.
[8] Universitas Indonesia (UI) Directorate of Information Systems and Technology. (2022). Campus Local DNS Caching and Subnet Isolation Performance Evaluation.
[9] Universitas Multimedia Nusantara (UMN) IT Infrastructure Team. (2023). Student Network Quality of Service (QoS) Classification and Evening Peak Latency Stabilization.

DOCUMENTATIONS
This section presents empirical field charts, the Before vs. After network topology comparison, and live screenshots captured from the running Dorm-WiFi Web Management Console (http://127.0.0.1:8888/) during experimental validation.

Figure 1: [Dormitory Wi-Fi] Multi-Point Indoor Signal Walk-Test (Left) and Resident Connectivity Survey Results, n = 15 (Right)

Figure 2: Network Topology & Architecture Comparison — Legacy [Student Dormitory] Wi-Fi (Left) vs. Proposed 5 GHz Relay + Upgraded QoS & Access Control Proxy (Right)

Figure 3: Before vs. After Quantitative Performance Comparison (Evening Ping Latency, DNS Resolution Time, and Packet Loss)

Figure 4: Live Web Console — 60-Second Throughput Graph (6 Mbps Shared Capacity, 243.9 MB Transferred) & Connected Device Manager ('my phone' Blocked, 1472 Blocked)

Figure 5: MAC Access Control List (Allow/Block Rules for [DEVICE MAC REDACTED]) and Website & Download Category/Domain Filtering Panel

Figure 6: Real-Time Activity Log Recording Timestamped MAC Blacklist Denials and Filtered Domains (mediafire.com, youtube.com, wechat.com)
