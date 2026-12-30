import ipaddress
import os
import platform
import re
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    import psutil
except ImportError:
    psutil = None

st.set_page_config(page_title="NEXORA | Network Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
.stApp{background:#0b1520;color:#e8f1f8;font-family:Manrope,sans-serif}
.block-container{max-width:1680px;padding:1rem 1.7rem 3rem}
header[data-testid="stHeader"]{background:rgba(10,20,31,.94)}
[data-testid="stSidebar"]{background:#0d1b28;border-right:1px solid #20394b}
[data-testid="stSidebar"] .block-container{padding:1.2rem .9rem}
h1,h2,h3,p,div{font-family:Manrope,sans-serif}
.brandbar{display:flex;align-items:center;gap:13px;padding:.25rem 0 1rem;border-bottom:1px solid #20394b;margin-bottom:1rem}
.brandmark{width:42px;height:42px;border-radius:12px;background:linear-gradient(145deg,#0e9dbb,#15506e);display:flex;align-items:center;justify-content:center;color:#eaffff;font-size:1.65rem;font-weight:800;box-shadow:0 0 24px #0b8eaa44}
.brandname{font-size:1.42rem;font-weight:800;letter-spacing:.09em;color:#eaf5fb}
.brandname span{color:#27c2df}
.brandmeta{font: .62rem 'DM Mono',monospace;color:#7895aa;letter-spacing:.12em}
.topline{display:flex;justify-content:space-between;align-items:center;color:#7e9aaf;font:.68rem 'DM Mono',monospace;padding:.35rem 0 .8rem}
.hero{padding:1.15rem 1.35rem;border:1px solid #23465b;border-radius:15px;background:linear-gradient(110deg,#142b3a,#102130 65%,#10283a);margin-bottom:1rem}
.hero h1{font-size:clamp(1.6rem,3vw,2.3rem);line-height:1.1;margin:.35rem 0;font-weight:800;letter-spacing:-.04em}
.hero p{color:#9db4c4;margin:0;font-size:.88rem}
.pill{display:inline-block;border:1px solid #236078;color:#63d8ed;background:#0c2a3a;border-radius:5px;padding:.22rem .55rem;font:500 .65rem 'DM Mono',monospace}
.panel{background:linear-gradient(145deg,#152737,#112231);border:1px solid #284254;border-radius:12px;padding:.9rem;min-height:100px}
.metric-label{color:#86a2b5;font-size:.68rem;letter-spacing:.09em;text-transform:uppercase}
.metric-value{font:800 1.4rem 'DM Mono',monospace;margin:.38rem 0 .12rem;overflow-wrap:anywhere}
.metric-sub{color:#7592a6;font-size:.68rem}
.section{font-size:1rem;font-weight:800;margin:.45rem 0 .7rem}
.notice{border:1px solid #24516a;background:#102838;padding:.7rem .9rem;border-radius:9px;color:#b6d5e3;font-size:.78rem}
.soon{color:#e8c477;background:#342b1c;border:1px solid #70552b;border-radius:4px;padding:.1rem .38rem;font-size:.58rem;font-weight:800;letter-spacing:.04em;white-space:nowrap}
.navitem{padding:.42rem .1rem;border-bottom:1px solid #20394b;font-size:.8rem}
.navsub{color:#9eafc5;font-size:.73rem;padding:.18rem .15rem .18rem .8rem}
.teaser{background:linear-gradient(120deg,#102c42,#151c3a 70%,#202344);border:1px solid #31516d;border-radius:16px;padding:1.3rem}
.teaser h2{font-size:1.8rem;font-weight:800;margin:.4rem 0}
.teaser p{color:#b4c7dc}
.footer{color:#688399;font-size:.7rem;text-align:center;padding:1.2rem 0 .3rem}
div[data-testid="stMetric"]{background:#152737;border:1px solid #284254;padding:11px 13px;border-radius:11px}
div[role="radiogroup"]{gap:.25rem}
div[role="radiogroup"] label{background:#142a39;border:1px solid #28485a;padding:.35rem .65rem;border-radius:7px}
.stTabs [data-baseweb="tab-list"]{gap:5px;background:#102130;padding:5px;border-radius:9px}
.stTabs [data-baseweb="tab"]{height:38px;background:transparent;border-radius:6px;color:#a9c0ce}
.stTabs [aria-selected="true"]{background:#16435a!important;color:#65d9ee!important}
[data-testid="stDataFrame"]{border:1px solid #294658;border-radius:10px;overflow:hidden}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# Approved architecture-based navigation: approved scope is not a claim of implementation.
CORE = {
"Platform & Administration": {
"Tenant & Organisation Management":["Tenants","Organisations & business units","Sites & locations","Profile and workspace settings"],
"Identity & Access":["Users & groups","Roles and permissions","Authentication & MFA","Access reviews"],
"Network Operations":["Device inventory","Authorised discovery","Monitoring & telemetry","Network topology","WAN and link health","Wireless visibility"],
"Vendor & Integration":["Vendor capability registry","Device adapters","API integrations","Secure edge collectors"],
"Configuration Governance":["Configuration backup","Configuration versions & diffs","Policy management","Approval and change control"],
"Shared Services":["Audit trail","Notifications","Reporting","Workflow orchestration"]
},
"ISP & Reseller Foundations": {
"Subscriber & Access":["Subscriber accounts","Packages & entitlements","Vouchers","Captive portal integration","RADIUS integration","Usage and access records"],
"Provider Operations":["Reseller hierarchy","POP and site management","Service status","Commissions and entitlement reporting"]
}
}
OTHER = {
"AI & Network Intelligence": {
"AI Core":["Model registry","Data preparation & feature pipelines","Inference services","Explainability & model governance","Copilot (permission-scoped)"],
"Predictive & Adaptive Analytics":["Anomaly detection","Time-series forecasting","Adaptive Hoeffding Tree","Concept and data drift monitoring","ADWIN / DDM / EDDM / HDDM / Page-Hinkley / KSWIN"]
},
"Network & Infrastructure": {
"Network Configuration Management":["Desired vs observed state","Configuration backup & restore","Configuration diffs","Policy enforcement","Approved automation & rollback"],
"Asset & Infrastructure Management":["Network equipment","Servers & storage","Endpoints","Virtualisation & containers","Cloud resources","Warranty & lifecycle"],
"Identity Governance & PAM":["Joiner / mover / leaver","Federation & SSO","Privileged access","Session controls","Service and device identities"]
},
"Cybersecurity & Governance": {
"SOC & SIEM":["Security event collection","Event normalisation & correlation","Threat intelligence","Detection & investigation","Incident response & evidence","Controlled SOAR"],
"GRC & Compliance":["Risk register","Policies and controls","Audit evidence","Privacy governance","Supplier risk","Business continuity","Regulatory intelligence"]
},
"Business & Enterprise": {
"Finance & Accounting":["General ledger","Billing & subscriptions","Payments & Mobile Money","Reconciliation","Commissions","Accounts receivable & payable","Expenses & budgets","Financial intelligence"],
"Service Desk & ITSM":["Incidents & requests","Problems & changes","Service catalogue","Knowledge base","Customer support portal","SLA management","Work orders & field service"],
"Projects & Enterprise Operations":["Project & portfolio management","Programme management","Work breakdown & scheduling","Resource capacity","Budgets, risks & dependencies","Workflow automation"],
"Supply Chain & Procurement":["Requisitions & RFQ","Purchase orders","Supplier management","Receiving & three-way match","Inventory & warehouses","Logistics & replenishment"],
"Business Intelligence & DataLab":["Data warehouse & lake","Semantic metrics","KPIs & scorecards","Dashboards & scheduled reports","Statistical & predictive analytics","Scenario modelling & DataLab"],
"CRM & Customer Lifecycle":["Accounts & contacts","Leads & opportunities","Sales pipeline","Quotations & proposals","Marketing campaigns","Customer onboarding & success","Retention & revenue growth"],
"HCM & Workforce":["Employee records","Organisation & positions","Recruitment & onboarding","Workforce planning","Attendance & leave","Skills & training","Performance & development"]
}
}
PROFILES = {
"Operating Profiles":["Home & Small Business","Business & Enterprise","ISP, WISP & Internet Reseller","Institution — General","Institution — Education","Institution — Healthcare","Financial Institution","Government & Public Sector","Industrial, Utilities & Critical Infrastructure","Hospitality, Retail & Customer-Facing","Telecommunications & Network Infrastructure Operators","Property & Facilities Management","Agriculture, Agribusiness & Smart Farming","Media, Broadcasting & Entertainment","Research, Science & Laboratory Infrastructure"],
"Shared Workspaces":["MSP / MSSP multi-customer workspace"]
}

def run_cmd(args, timeout=3):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
        return p.stdout.strip()
    except Exception:
        return ""

def parse_dns_dhcp():
    system=platform.system().lower()
    dns=[]; dhcp=[]
    gateway=active_gateway()
    if system=="windows":
        raw=run_cmd(["ipconfig","/all"],timeout=4)
        for line in raw.splitlines():
            m=re.search(r"DNS Servers?\s*\.?:\s*([0-9a-fA-F:.]+)",line,re.I)
            if m: dns.append(m.group(1).strip())
            m=re.search(r"DHCP Server\s*\.?:\s*([0-9a-fA-F:.]+)",line,re.I)
            if m: dhcp.append(m.group(1).strip())
            # Continuation lines for multiple DNS servers
            if dns and not re.search(r"DNS Servers?",line,re.I):
                candidate=line.strip()
                if re.fullmatch(r"[0-9a-fA-F:.]+",candidate) and (":" in candidate or re.match(r"\d+\.\d+",candidate)):
                    if candidate not in dns: dns.append(candidate)
    elif system=="darwin":
        raw=run_cmd(["scutil","--dns"],timeout=4)
        dns=re.findall(r"nameserver\[\d+\]\s*:\s*([0-9a-fA-F:.]+)",raw)
        # DHCP server is available per interface via ipconfig getpacket; inspect common active interfaces.
        for iface in ("en0","en1","en2"):
            packet=run_cmd(["ipconfig","getpacket",iface],timeout=2)
            m=re.search(r"server_identifier\s*\(ip\):\s*([0-9.]+)",packet)
            if m: dhcp.append(m.group(1))
    else:
        try:
            with open("/etc/resolv.conf",encoding="utf-8") as f:
                for line in f:
                    m=re.match(r"\s*nameserver\s+([^\s#]+)",line)
                    if m: dns.append(m.group(1))
        except Exception: pass
        # NetworkManager can expose DHCP lease options without changing network state.
        raw=run_cmd(["nmcli","-t","-f","DHCP4.OPTION","device","show"],timeout=3)
        for m in re.finditer(r"(?:dhcp_server_identifier|dhcp_server|routers)[=:]([^,\n]+)",raw,re.I):
            val=m.group(1).strip()
            if val and val not in dhcp: dhcp.append(val)
        # systemd-networkd lease files are another read-only source.
        if not dhcp:
            for p in ("/run/systemd/netif/leases/1","/run/systemd/netif/leases/2"):
                try:
                    data=open(p,encoding="utf-8").read()
                    m=re.search(r"SERVER_ADDRESS=([^\n]+)",data)
                    if m: dhcp.append(m.group(1).strip())
                except Exception: pass
    return list(dict.fromkeys(dns)),list(dict.fromkeys(dhcp))


def active_gateway():
    """Read the OS default route using native tools; does not contact or log into the router."""
    system=platform.system().lower()
    if system=="windows":
        # PowerShell exposes the active IPv4 default route more reliably than parsing localised ipconfig output.
        ps=run_cmd(["powershell","-NoProfile","-Command",
                    "(Get-NetRoute -DestinationPrefix '0.0.0.0/0' -AddressFamily IPv4 | Sort-Object RouteMetric | Select-Object -First 1 -ExpandProperty NextHop)"],timeout=4)
        if ps and ps not in ("0.0.0.0","::"): return ps.splitlines()[0].strip()
        raw=run_cmd(["route","print","-4"],timeout=3)
        for line in raw.splitlines():
            parts=line.split()
            if len(parts)>=3 and parts[0]=="0.0.0.0" and parts[1]=="0.0.0.0":
                return parts[2]
        raw=run_cmd(["ipconfig","/all"],timeout=4)
        for line in raw.splitlines():
            m=re.search(r"Default Gateway\s*\.?:\s*([0-9.]+)",line,re.I)
            if m and m.group(1)!="0.0.0.0": return m.group(1)
    elif system=="darwin":
        raw=run_cmd(["route","-n","get","default"])
        m=re.search(r"gateway:\s*([^\s]+)",raw)
        if m: return m.group(1)
    else:
        raw=run_cmd(["ip","-4","route","show","default"])
        m=re.search(r"(?:^|\s)via\s+([0-9.]+)",raw)
        if m: return m.group(1)
        raw=run_cmd(["ip","route","get","1.1.1.1"])
        m=re.search(r"\bvia\s+([0-9.]+)",raw)
        if m: return m.group(1)
    return "Unavailable"

def active_lan_sweep(network):
    """Optional, rate-limited ICMP discovery of private IPv4 /24 hosts only."""
    try:
        net=ipaddress.ip_network(network,strict=False)
        if not net.is_private or net.version!=4 or net.prefixlen<24:
            return []
        targets=[str(ip) for ip in net.hosts()]
    except Exception:
        return []
    system=platform.system().lower()
    def probe(ip):
        if system=="windows":
            cmd=["ping","-n","1","-w","650",ip]
        elif system=="darwin":
            cmd=["ping","-c","1","-W","650",ip]
        else:
            cmd=["ping","-c","1","-W","1",ip]
        try:
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=1.6)
            return ip if result.returncode==0 else None
        except Exception:
            return None
    found=[]
    with ThreadPoolExecutor(max_workers=48) as pool:
        futures=[pool.submit(probe,ip) for ip in targets]
        for future in as_completed(futures):
            hit=future.result()
            if hit: found.append(hit)
    return sorted(found,key=lambda x:ipaddress.ip_address(x))

def topology_chart(info, devices):
    gateway=info.get("Default gateway","Unavailable")
    local=info.get("Local IPv4","Unavailable")
    usable=[]
    for row in devices:
        ip=row.get("IP address")
        if ip and ip not in (gateway,local) and ip not in ("0.0.0.0",):
            usable.append(row)
    usable=usable[:40]
    labels=["Gateway\n"+gateway,"This device\n"+local]+[
        (d.get("Device label") or "Observed device")+"\n"+d.get("IP address","") for d in usable]
    xs=[0,0]+[(-1.0+2.0*i/max(1,len(usable)-1)) for i in range(len(usable))]
    ys=[1.25,0.45]+[-0.45 for _ in usable]
    fig=go.Figure()
    for i in range(1,len(labels)):
        fig.add_trace(go.Scatter(x=[xs[0],xs[i]],y=[ys[0],ys[i]],mode="lines",
            line=dict(color="#31516d",width=1.5),hoverinfo="skip",showlegend=False))
    colors=["#52e0a0","#55d6e8"]+["#e7bd70"]*len(usable)
    sizes=[28,24]+[17]*len(usable)
    fig.add_trace(go.Scatter(x=xs,y=ys,mode="markers+text",text=labels,textposition="bottom center",
        marker=dict(size=sizes,color=colors,line=dict(color="#d9e8f7",width=1)),
        hovertext=["Default gateway","Local computer"]+[d.get("MAC address","MAC not reported") for d in usable],
        hovertemplate="%{text}<br>%{hovertext}<extra></extra>",showlegend=False))
    fig.update_layout(height=440,margin=dict(l=10,r=10,t=15,b=55),paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",font_color="#d9e8f7",xaxis=dict(visible=False),yaxis=dict(visible=False),
        hovermode="closest")
    return fig

def discover():
    system=platform.system().lower()
    host=socket.gethostname()
    ip="Unavailable"; gateway="Unavailable"; mask="Unavailable"; iface="Unknown"; subnet="Unavailable"
    # Select the interface used for the default route by opening a UDP socket; no packet is sent.
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        s.connect(("192.0.2.1",80))
        ip=s.getsockname()[0]
        s.close()
    except Exception:
        try: ip=socket.gethostbyname(host)
        except Exception: pass
    if system=="windows":
        raw=run_cmd(["ipconfig","/all"],timeout=4)
        blocks=re.split(r"\r?\n\s*\r?\n",raw)
        for block in blocks:
            if ip in block:
                m=re.search(r"Subnet Mask\s*\.?:\s*([0-9.]+)",block,re.I)
                if m: mask=m.group(1)
                m=re.search(r"Default Gateway\s*\.?:\s*([0-9.]+)",block,re.I)
                if m: gateway=m.group(1)
                m=re.search(r"adapter\s+([^:\r\n]+)",block,re.I)
                if m: iface=m.group(1).strip()
                break
    elif system=="darwin":
        raw=run_cmd(["route","-n","get","default"])
        m=re.search(r"gateway:\s*([^\s]+)",raw); gateway=m.group(1) if m else gateway
        m=re.search(r"interface:\s*([^\s]+)",raw); iface=m.group(1) if m else iface
        if iface!="Unknown":
            raw2=run_cmd(["ifconfig",iface])
            m=re.search(r"netmask\s+0x([0-9a-fA-F]+)",raw2)
            if m:
                try: mask=socket.inet_ntoa(int(m.group(1),16).to_bytes(4,"big"))
                except Exception: pass
    else:
        raw=run_cmd(["ip","route","show","default"])
        parts=raw.split()
        if "via" in parts: gateway=parts[parts.index("via")+1]
        if "dev" in parts: iface=parts[parts.index("dev")+1]
        if iface!="Unknown":
            raw2=run_cmd(["ip","-o","-f","inet","addr","show","dev",iface])
            m=re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+/\d+)",raw2)
            if m:
                try:
                    net=ipaddress.ip_interface(m.group(1)); mask=str(net.netmask); subnet=str(net.network)
                except Exception: pass
    if mask=="Unavailable" and psutil:
        try:
            for name,addrs in psutil.net_if_addrs().items():
                for a in addrs:
                    if a.family==socket.AF_INET and a.address==ip:
                        mask=a.netmask or mask; iface=name
        except Exception: pass
    if subnet=="Unavailable" and ip!="Unavailable" and mask!="Unavailable":
        try: subnet=str(ipaddress.ip_network(f"{ip}/{mask}",strict=False))
        except Exception: pass
    dns,dhcp=parse_dns_dhcp()
    return {"Hostname":host,"Default gateway":gateway,"Local IPv4":ip,"Subnet / network":subnet,"Subnet mask":mask,
            "DNS servers":", ".join(dns) if dns else "Not exposed by this OS/network configuration",
            "DHCP server":", ".join(dhcp) if dhcp else "Not exposed by this OS/network configuration",
            "Active interface":iface,"Operating system":platform.platform()}

def arp_devices():
    cmd=["arp","-a"] if platform.system().lower()=="windows" else ["arp","-an"]
    raw=run_cmd(cmd,timeout=3); rows=[]
    for line in raw.splitlines():
        ips=re.findall(r"\(?([0-9]{1,3}(?:\.[0-9]{1,3}){3})\)?",line)
        macs=re.findall(r"(?i)(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}",line)
        if ips:
            rows.append({"IP address":ips[0],"MAC address":macs[0].replace("-",":").upper() if macs else "Not reported","Device label":"Observed in local ARP cache","Visibility":"Best-effort"})
    return rows

def demo_data():
    return {"Hostname":"nexora-demo","Default gateway":"192.168.1.1","Local IPv4":"192.168.1.25","Subnet / network":"192.168.1.0/24","Subnet mask":"255.255.255.0","DNS servers":"192.168.1.1, 1.1.1.1","DHCP server":"192.168.1.1","Active interface":"Ethernet (sample)","Operating system":"Demonstration environment"}

def metric(label,value,sub,accent="#eef5ff"):
    st.markdown(f'<div class="panel"><div class="metric-label">{label}</div><div class="metric-value" style="color:{accent}">{value}</div><div class="metric-sub">{sub}</div></div>',unsafe_allow_html=True)

def show_menu(group, data):
    with st.expander(group,expanded=False):
        for module,subs in data.items():
            st.markdown(f'<div class="navitem"><b>{module}</b> <span class="soon">COMING SOON</span></div>',unsafe_allow_html=True)
            for sub in subs:
                st.markdown(f'<div class="navsub">↳ {sub} <span class="soon">COMING SOON</span></div>',unsafe_allow_html=True)

st.markdown("""
<div class="brandbar">
 <img src="/app/static/assets/nexora_logo.svg" alt="NEXORA Network Intelligence" style="width:260px;max-width:48%;height:auto"/>
 <div style="margin-left:auto;text-align:right"><div class="brandmeta">BAIDEN NETWORK TECHNOLOGIES</div><div style="color:#55d6e8;font-size:.72rem;letter-spacing:.12em">NETWORK INTELLIGENCE · EARLY PREVIEW</div></div>
</div>
<div class="topline"><span>NETWORK OPERATIONS / LIVE PREVIEW</span><span>● EARLY ACCESS &nbsp; | &nbsp; MULTI-VENDOR DESIGN</span></div>
<div class="hero">
 <div class="pill">NEXORA NETWORK INTELLIGENCE</div>
 <h1>Network Operations Centre</h1>
 <p>Unified visibility from gateway to connected devices — designed for homes, businesses, service providers and enterprise infrastructure.</p>
</div>
""",unsafe_allow_html=True)

# Persistent primary navigation: key destinations remain visible across the top.
pages=["Home","Network overview","Network identity","Device visibility","Live device map","NEXORA modules","Operating profiles","About NEXORA"]
page=st.radio("Primary navigation",pages,horizontal=True,label_visibility="collapsed")
with st.sidebar:
    st.markdown('<div class="brandbar"><div class="brandmark">N</div><div><div class="brandname">NEX<span>ORA</span></div><div class="brandmeta">CONTROL CENTRE</div></div></div>',unsafe_allow_html=True)
    st.markdown("**WORKSPACE**")
    st.caption("Network intelligence preview")
    st.divider()
    st.markdown("**CONNECTION SOURCE**")
    source=st.radio("Choose data source",["Auto-detect this computer's network","Demonstration data"],index=0,label_visibility="collapsed")
    st.caption("Live mode reads the OS network interface of the machine running this app.")
    st.divider()
    st.markdown("**PLATFORM NAVIGATION**")
    for g,d in CORE.items(): show_menu(g,d)
    for g,d in OTHER.items(): show_menu(g,d)
    with st.expander("Operating profiles"):
        for item in PROFILES["Operating Profiles"]:
            st.markdown(f'<div class="navitem">{item} <span class="soon">COMING SOON</span></div>',unsafe_allow_html=True)
        st.markdown('<div class="navitem">MSP / MSSP shared workspace <span class="soon">COMING SOON</span></div>',unsafe_allow_html=True)

info=discover() if source.startswith("Auto") else demo_data()
if source.startswith("Auto"):
    data_note="LIVE LOCAL CONFIGURATION · detected on the computer running this Streamlit process"
else:
    data_note="DEMONSTRATION DATA · illustrative values, not live network telemetry"
st.markdown(f'<div class="notice">ⓘ {data_note}. If this app is hosted on Streamlit Community Cloud, these values describe the cloud server, not your visitor device or private LAN. Run locally on the target network for local connection details.</div>',unsafe_allow_html=True)

if page=="Home":
    st.markdown("""
    <div class="teaser" style="padding:1.8rem 2rem;margin-top:.3rem">
      <div class="pill">INTRODUCING NEXORA · PRODUCT TEASER</div>
      <h2 style="font-size:2.35rem;margin-top:.8rem">One intelligent platform.<br>Every network. Connected operations.</h2>
      <p style="font-size:1rem;max-width:980px">NEXORA is a proposed modular, vendor-independent Network Operations, Intelligence and Business Management Platform from Baiden Network Technologies. It is designed to bring network visibility, infrastructure operations, cybersecurity, adaptive analytics and business workflows into one coherent environment.</p>
      <p><b>From the home network to service providers and complex enterprise infrastructure.</b></p>
    </div>
    """,unsafe_allow_html=True)
    st.markdown("### Project overview")
    st.write("NEXORA aims to help operators understand what is connected, see how infrastructure is performing, detect emerging issues, govern changes and coordinate the services that depend on their networks. The architecture is multi-tenant and multi-vendor, with operating profiles that tailor modules, policies and workflows to different environments. The teaser demonstrates the visual direction and selected local network discovery functions; the wider platform remains on the development roadmap.")
    a,b,c=st.columns(3)
    with a:
        st.markdown('<div class="panel"><div class="metric-label">NETWORK VISIBILITY</div><div class="metric-value">Discover</div><div class="metric-sub">Gateway, addressing, devices, topology and service health.</div></div>',unsafe_allow_html=True)
    with b:
        st.markdown('<div class="panel"><div class="metric-label">INTELLIGENCE</div><div class="metric-value">Understand</div><div class="metric-sub">Analytics, anomaly detection, forecasting and adaptive learning.</div></div>',unsafe_allow_html=True)
    with c:
        st.markdown('<div class="panel"><div class="metric-label">OPERATIONS</div><div class="metric-value">Improve</div><div class="metric-sub">Security, governance, automation and business workflows.</div></div>',unsafe_allow_html=True)
    st.markdown("### Tools and technologies")
    st.write("The following is the intended technology direction. Final selections will be validated during engineering and implementation; not every technology is part of the current teaser.")
    tech=[("Application & APIs","Python, Streamlit for the teaser, FastAPI for planned services, REST APIs and WebSockets."),("Data & messaging","PostgreSQL, Redis, time-series storage, message queues/event streaming and structured telemetry pipelines."),("Deployment & infrastructure","Docker, Docker Compose, Linux, Git/GitHub, CI/CD; Kubernetes may be considered for larger deployments."),("Network integration","SNMP, ICMP, syslog, SSH, vendor APIs, NETCONF/RESTCONF where supported, RADIUS and secure local collectors."),("Observability & security","Metrics, logs, traces, RBAC, MFA, secrets management, encryption, audit trails and policy-controlled automation.")]
    for title,desc in tech:
        st.markdown(f'<div class="navitem"><b>{title}</b><br><span style="color:#9eb4c5">{desc}</span></div>',unsafe_allow_html=True)
    st.markdown("### Machine learning and adaptive intelligence")
    st.write("NEXORA's planned intelligence layer will combine statistical methods, supervised and unsupervised learning, time-series forecasting and online learning. Model choice will depend on data availability, explainability, compute limits and the operating profile.")
    ml=[("Anomaly detection","Isolation Forest, Local Outlier Factor, robust statistical baselines and autoencoder-based approaches where justified."),("Forecasting","Classical time-series models and neural forecasting candidates such as LSTM or Temporal Fusion Transformer for suitable datasets."),("Adaptive / streaming learning","Adaptive Hoeffding Tree for evolving data streams, with concept-drift monitoring and response."),("Drift detection","ADWIN, DDM, EDDM, HDDM, Page-Hinkley and KSWIN as candidate detectors."),("Model governance","Model registry, versioning, explainability, evaluation, monitoring, rollback and human oversight.")]
    for title,desc in ml:
        st.markdown(f'<div class="navitem"><b>{title}</b><br><span style="color:#9eb4c5">{desc}</span></div>',unsafe_allow_html=True)
    st.markdown("### Future works and roadmap")
    st.write("Future development includes production-grade multi-vendor adapters, secure on-premise collectors, deeper Starlink and consumer-router support where interfaces permit, richer topology and traffic analytics, mobile-friendly operations, integrations with external business systems, and deployment options for cloud, hybrid and fully on-premise environments.")
    st.markdown('<div class="notice"><b>Agentic AI — future phase:</b> introduce permission-scoped AI agents that can investigate alerts, correlate network and service context, recommend remediation, prepare change plans and coordinate approved workflows. High-impact actions will require role-based permissions, audit logging, policy checks and human approval. Agents will not be given unrestricted control of customer infrastructure.</div>',unsafe_allow_html=True)
    st.markdown("### Explore the teaser")
    st.write("Use the navigation above to inspect detected network identity, best-effort device visibility, a logical LAN topology preview, the approved platform module map and the operating profiles NEXORA is intended to support.")

elif page=="Network overview":
    st.markdown("### Live network overview")
    cols=st.columns(4)
    with cols[0]: metric("Gateway",info["Default gateway"],"Detected default route","#55d6e8")
    with cols[1]: metric("Local IPv4",info["Local IPv4"],"Active host address")
    with cols[2]: metric("Subnet",info["Subnet / network"],"Derived from active interface")
    with cols[3]: metric("DNS servers",info["DNS servers"],"Resolver configuration")
    l,r=st.columns([1.15,1],gap="large")
    with l:
        st.markdown("#### Network traffic intelligence")
        xs=pd.date_range(end=datetime.now(),periods=24,freq="h")
        import math,random
        down=[38+14*math.sin(i/3)+random.Random(i).uniform(-5,5) for i in range(24)]
        up=[11+4*math.sin(i/2)+random.Random(i+30).uniform(-2,2) for i in range(24)]
        fig=go.Figure()
        fig.add_trace(go.Scatter(x=xs,y=down,name="Download (illustrative)",mode="lines",line=dict(color="#55d6e8",width=3),fill="tozeroy",fillcolor="rgba(85,214,232,.08)"))
        fig.add_trace(go.Scatter(x=xs,y=up,name="Upload (illustrative)",mode="lines",line=dict(color="#52e0a0",width=2)))
        fig.update_layout(height=280,margin=dict(l=8,r=8,t=22,b=8),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#91a2bb",legend=dict(orientation="h",y=1.12,x=0),xaxis=dict(showgrid=False),yaxis=dict(title="Mbps",gridcolor="#22314a"))
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        st.caption("Traffic chart is illustrative until a local collector or gateway telemetry source is connected.")
    with r:
        st.markdown("#### Connection identity")
        for k in ("Hostname","Default gateway","Local IPv4","Subnet / network","Subnet mask","DNS servers","DHCP server","Active interface"):
            st.markdown(f'<div class="navitem" style="display:flex;justify-content:space-between;gap:1rem"><span style="color:#91a2bb">{k}</span><b style="text-align:right;font-family:DM Mono,monospace;font-size:.76rem">{info[k]}</b></div>',unsafe_allow_html=True)
elif page=="Network identity":
    st.markdown("### Real connection details")
    st.caption("Read-only operating-system network configuration. No gateway login or configuration changes are attempted.")
    for k,v in info.items():
        st.markdown(f'<div class="navitem" style="display:flex;justify-content:space-between;gap:1rem"><span style="color:#91a2bb">{k}</span><b style="text-align:right;font-family:DM Mono,monospace;font-size:.8rem">{v}</b></div>',unsafe_allow_html=True)
    st.write("")
    st.download_button("Download detected network details (CSV)",pd.DataFrame([info]).to_csv(index=False).encode(),file_name="nexora-network-identity.csv",mime="text/csv")
elif page=="Device visibility":
    st.markdown("### Devices visible to this computer")
    rows=arp_devices() if source.startswith("Auto") else [
        {"IP address":"192.168.1.1","MAC address":"A4:5E:60:11:20:01","Device label":"Gateway (sample)","Visibility":"Sample"},
        {"IP address":"192.168.1.12","MAC address":"80:2A:A8:31:4C:90","Device label":"Office laptop (sample)","Visibility":"Sample"},
        {"IP address":"192.168.1.18","MAC address":"D0:37:45:8B:21:10","Device label":"Reception PC (sample)","Visibility":"Sample"}]
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info("No peer entries were available in the local ARP cache. This does not mean the network has no connected devices.")
    st.markdown('<div class="notice">ARP cache visibility is partial and depends on recent local communication. Full authorised discovery and device inventory require a local collector and explicitly scoped discovery.</div>',unsafe_allow_html=True)

elif page=="Live device map":
    st.markdown("### Live network topology")
    st.caption("A logical LAN map, not a geographic map. Nodes are based on the host's neighbour/ARP cache and optional local discovery.")
    col_a,col_b=st.columns([1,2])
    with col_a:
        run_sweep=st.checkbox("Run active discovery sweep",value=False,help="Pings hosts only within a detected private IPv4 /24 subnet. Some devices block ping and will not appear.")
    with col_b:
        st.caption("Refresh re-reads the current gateway route and local neighbour cache. Active sweep is optional and limited to a private /24.")
    if st.button("↻ Refresh live network map",type="primary"):
        st.rerun()
    if source.startswith("Auto"):
        live_info=discover()
        live_rows=arp_devices()
        if run_sweep and live_info.get("Subnet / network")!="Unavailable":
            with st.spinner("Checking reachable hosts on the local private /24…"):
                alive=active_lan_sweep(live_info["Subnet / network"])
            known={r.get("IP address") for r in live_rows}
            for ip in alive:
                if ip not in known:
                    live_rows.append({"IP address":ip,"MAC address":"Not in ARP cache","Device label":"ICMP-responsive host","Visibility":"Active ping response"})
    else:
        live_info=info
        live_rows=[
            {"IP address":"192.168.1.12","MAC address":"80:2A:A8:31:4C:90","Device label":"Office laptop (sample)","Visibility":"Sample"},
            {"IP address":"192.168.1.18","MAC address":"D0:37:45:8B:21:10","Device label":"Reception PC (sample)","Visibility":"Sample"},
            {"IP address":"192.168.1.24","MAC address":"2C:F0:5D:9A:01:62","Device label":"Staff phone (sample)","Visibility":"Sample"}]
    st.markdown(f'<div class="notice">Gateway: <b>{live_info["Default gateway"]}</b> &nbsp; · &nbsp; Local device: <b>{live_info["Local IPv4"]}</b> &nbsp; · &nbsp; Observed peers: <b>{len(live_rows)}</b></div>',unsafe_allow_html=True)
    st.plotly_chart(topology_chart(live_info,live_rows),use_container_width=True,config={"displayModeBar":False})
    if live_rows:
        st.dataframe(pd.DataFrame(live_rows),use_container_width=True,hide_index=True)
    else:
        st.info("No peer devices were visible in the current neighbour/ARP cache. Try the optional private /24 discovery sweep.")
    st.caption("Important: this is best-effort visibility, not a guaranteed inventory. Devices that are asleep, isolated, firewalled or silent may not appear. The gateway node is inferred from the OS default route; its management telemetry is not being queried.")

elif page=="NEXORA modules":
    st.markdown("### NEXORA platform modules")
    st.caption("Descriptions summarise the intended role of each module. All modules below are planned architecture scope; COMING SOON does not mean the capability is currently released.")
    module_desc={
      "Tenant & Organisation Management":"Structures customers, organisations, business units, sites and workspaces in a secure multi-tenant platform.",
      "Identity & Access":"Manages users, groups, roles, authentication, MFA and access reviews.",
      "Network Operations":"Provides device inventory, authorised discovery, monitoring, telemetry, topology and link visibility.",
      "Vendor & Integration":"Connects heterogeneous network vendors and external systems through adapters, APIs and secure edge collectors.",
      "Configuration Governance":"Controls configuration versions, backups, policies, approvals and auditable changes.",
      "Shared Services":"Provides common audit, notifications, reporting and workflow services across the platform.",
      "Subscriber & Access":"Supports ISP subscriber records, service packages, vouchers, captive portal and RADIUS-based access workflows.",
      "Provider Operations":"Supports reseller structures, POPs, provider service status and operational reporting.",
      "AI Core":"Hosts data pipelines, model lifecycle services, inference, explainability and permission-scoped AI assistance.",
      "Predictive & Adaptive Analytics":"Detects anomalies, forecasts trends and adapts to changing network behaviour using online learning and drift detection.",
      "Network Configuration Management":"Compares intended and observed states and governs approved configuration deployment, restore and rollback.",
      "Asset & Infrastructure Management":"Tracks network equipment, compute, endpoints, virtualisation, cloud assets and lifecycle information.",
      "Identity Governance & PAM":"Governs privileged identities, access lifecycle, federation, service accounts and privileged sessions.",
      "SOC & SIEM":"Collects and correlates security events to support threat detection, investigation and controlled response.",
      "GRC & Compliance":"Coordinates risks, policies, controls, audit evidence, privacy, supplier risk and continuity planning.",
      "Finance & Accounting":"Supports billing, payments, reconciliation, accounting, budgets, commissions and financial reporting.",
      "Service Desk & ITSM":"Manages incidents, requests, problems, changes, service catalogues, SLAs and field work.",
      "Projects & Enterprise Operations":"Coordinates projects, programmes, schedules, resources, budgets, risks and dependencies.",
      "Supply Chain & Procurement":"Manages purchasing, suppliers, receiving, inventory, warehouses and replenishment workflows.",
      "Business Intelligence & DataLab":"Turns operational and business data into governed metrics, dashboards, reports and analytical models.",
      "CRM & Customer Lifecycle":"Supports customer accounts, sales pipelines, quotations, onboarding, campaigns and retention.",
      "HCM & Workforce":"Manages employee records, recruitment, workforce planning, attendance, skills and development."}
    for group,data in list(CORE.items())+list(OTHER.items()):
        st.markdown(f"#### {group}")
        for module,subs in data.items():
            st.markdown(f'<div class="navitem"><b>{module}</b> <span class="soon">COMING SOON</span><br><span style="color:#9eb4c5">{module_desc.get(module, "A modular capability area within the NEXORA platform.")}</span></div>',unsafe_allow_html=True)
            with st.expander(f"View planned components · {module}"):
                for sub in subs: st.markdown(f"- {sub} <span class='soon'>COMING SOON</span>",unsafe_allow_html=True)
elif page=="Operating profiles":
    st.markdown("### NEXORA operating profiles")
    st.caption("Profiles tailor dashboards, policies, terminology, integrations and workflows to each environment. These are planned configurations, not released products.")
    profile_desc={
      "Home & Small Business":"Simple network visibility and guided support for homes and businesses with fewer than 20 devices and no dedicated IT team.",
      "Business & Enterprise":"Centralised monitoring, governance, security and service workflows for multi-site and larger organisations.",
      "ISP, WISP & Internet Reseller":"Subscriber lifecycle, access control, bandwidth/service visibility, POP operations, reseller and billing workflows.",
      "Institution — General":"Shared institutional operations for campuses, offices and organisations with multiple departments and facilities.",
      "Institution — Education":"Connectivity and infrastructure operations for schools, colleges, universities, labs and campus networks.",
      "Institution — Healthcare":"Network and connected-facility visibility designed around availability, access governance and sensitive environments.",
      "Financial Institution":"Secure, auditable infrastructure operations for banks, fintechs, payment providers and financial services.",
      "Government & Public Sector":"Governed infrastructure and service operations for public agencies, local authorities and government institutions.",
      "Industrial, Utilities & Critical Infrastructure":"Monitoring and controlled operations for industrial networks, utilities, OT-adjacent systems and essential services.",
      "Hospitality, Retail & Customer-Facing":"Connectivity and service management for hotels, restaurants, shops, branches and customer Wi-Fi environments.",
      "Telecommunications & Network Infrastructure Operators":"Multi-vendor network operations for telecom operators, infrastructure providers, towers, fibre and access networks.",
      "Property & Facilities Management":"Technology and facilities visibility across buildings, estates, campuses, tenants and managed properties.",
      "Agriculture, Agribusiness & Smart Farming":"Connectivity and operational technology support for farms, irrigation, sensors, agribusiness and remote sites.",
      "Media, Broadcasting & Entertainment":"Network and facility operations for broadcasters, studios, production, streaming and entertainment venues.",
      "Research, Science & Laboratory Infrastructure":"Managed connectivity and infrastructure for research centres, laboratories, scientific instruments and specialist environments.",
      "MSP / MSSP shared workspace":"A shared multi-customer workspace for managed service and security providers, with tenant isolation, delegated access and consolidated operations."}
    for profile in PROFILES["Operating Profiles"]+["MSP / MSSP shared workspace"]:
        st.markdown(f'<div class="navitem"><b>{profile}</b> <span class="soon">COMING SOON</span><br><span style="color:#9eb4c5">{profile_desc.get(profile, "A configurable operating profile for the NEXORA platform.")}</span></div>',unsafe_allow_html=True)
elif page=="About NEXORA":
    st.markdown("### Baiden Network Technologies")
    st.write("Baiden Network Technologies is the technology venture behind NEXORA. Its direction is to develop practical, intelligent and integrated technology for monitoring, managing, securing and operating connected infrastructure. NEXORA is the flagship platform vision, bringing network engineering, adaptive intelligence, cybersecurity and business operations into one modular ecosystem.")
    st.markdown("### Founder")
    left,right=st.columns([1,2],gap="large")
    with left:
        st.image("assets/isaac_baiden.jpg",caption="Isaac Baiden",use_container_width=True)
    with right:
        st.markdown("## Isaac Baiden")
        st.write("Founder and product vision lead behind NEXORA, guiding the concept and architecture with a focus on bringing network engineering, adaptive intelligence and practical business technology into one coherent platform.")
        st.markdown("**Location:** Sunyani, Ghana  \n**Email:** [isbaiden.fx@gmail.com](mailto:isbaiden.fx@gmail.com)  \n**Phone:** [+233 55 464 4909](tel:+233554644909)")
    st.markdown("### Project vision")
    st.write("Make complex networks and connected operations easier to understand, manage, protect and improve — from a home router to multi-site enterprise and service-provider infrastructure.")
    st.caption("This founder introduction uses the project information supplied for the teaser. Additional verified biography details can be added later if desired.")

st.write("")
st.markdown("""
<div class="teaser">
 <div class="brand">THE NEXT CHAPTER OF NETWORK MANAGEMENT</div>
 <h2>Meet NEXORA.</h2>
 <p>NEXORA is a modular, vendor-independent Network Operations and Business Management Platform by BAIDEN NETWORK TECHNOLOGIES.</p>
 <p><b>Intelligent monitoring · Adaptive analytics · Multi-vendor operations · Security intelligence · Complete business workflows</b></p>
 <span class="pill">BUILDING THE FUTURE OF CONNECTIVITY</span>
 <p style="font-size:.86rem;margin-top:1rem;margin-bottom:0">Approved architecture scope: Parts 1–23. Product capabilities remain under development and are not represented as released.</p>
</div>
""",unsafe_allow_html=True)
st.markdown('<div class="footer">◈ NEXORA BY BAIDEN NETWORK TECHNOLOGIES · EARLY PREVIEW<br>One platform. Every network. Complete control.</div>',unsafe_allow_html=True)
