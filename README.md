# NEXORA Network Intelligence — Teaser v0.5

A branded Streamlit product teaser for NEXORA, the proposed modular, vendor-independent Network Operations, Intelligence and Business Management Platform from Baiden Network Technologies.

## What's included

- Expanded **Home** page introducing NEXORA, its project vision, intended tools and technologies, machine-learning/adaptive-intelligence direction, future work and Agentic AI roadmap.
- NEXORA logo and founder profile with the founder photograph supplied for this project.
- Founder contact details: Sunyani, Ghana; `isbaiden.fx@gmail.com`; `+233554644909`.
- Network identity discovery for hostname, local IPv4, default gateway, subnet/network, subnet mask, DNS and best-effort DHCP information.
- Best-effort local ARP visibility and logical LAN topology, with optional scoped private IPv4 `/24` ping discovery.
- Expanded descriptions of all platform modules and operating profiles, including the MSP/MSSP shared workspace.
- Persistent top navigation and a dark NOC-inspired interface.

## Important capability and privacy notes

When running locally, the app can inspect the operating-system network configuration of the computer running Streamlit. On Streamlit Community Cloud, the app runs on the cloud server and cannot read a visitor's private LAN. Use demonstration mode for the public teaser until a secure local collector/backend is implemented.

Network discovery is best-effort. ARP/neighbour cache entries and ICMP responses are not a guaranteed inventory. Some devices may be asleep, isolated, firewalled or silent. The app does not log into or reconfigure the router. Traffic graphs in the teaser are illustrative and labelled as such; they are not actual gateway throughput measurements.

The expanded platform modules, integrations, AI models and Agentic AI features are roadmap intentions, not currently released functionality. Technology and model choices are candidates for engineering validation, not a final bill of materials.

Never commit router credentials, API tokens, private keys or customer network exports to a public repository.

## Run locally

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows
.venv\\Scripts\\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Select **Auto-detect this computer's network** to inspect the machine running the app, or **Demonstration data** for illustrative values.

## Deploy to Streamlit Community Cloud

1. Push the repository contents to GitHub.
2. Sign in at https://share.streamlit.io/ using GitHub.
3. Create an app, select the repository and branch, and set the main file to `app.py`.
4. Deploy. Use demonstration data for public visitors; cloud deployment cannot inspect their private LAN.

## Architecture positioning

The module navigation reflects the approved NEXORA architecture scope (Parts 1–23). All modules and profiles are marked **COMING SOON** to distinguish approved/planned scope from implemented functionality.

## v0.5 additions

- Expanded product homepage and project introduction.
- Tools/technology overview, candidate ML models, adaptive learning and concept-drift methods.
- Future roadmap including governed Agentic AI with human approval for high-impact actions.
- Descriptions for every platform module and operating profile.
- Founder photograph, contact details and NEXORA logo.
