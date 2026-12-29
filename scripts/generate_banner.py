"""Render the animated banner: a photo background with live telemetry on top."""

import base64
import os
import sys
from datetime import datetime, timezone
from html import escape

from update_profile import ASSETS, LOGIN, fetch

API = f"https://api.github.com/users/{LOGIN}"
ISS_API = "https://api.wheretheiss.at/v1/satellites/25544"
ISS_FALLBACK_API = "http://api.open-notify.org/iss-now.json"


def github_status():
    token = os.environ.get("GITHUB_TOKEN")
    user = fetch(API, token=token)
    repos = fetch(f"{API}/repos?sort=pushed&per_page=10", token=token)
    # This repository is skipped because the workflow itself pushes to it.
    latest = next(
        (r["name"] for r in repos if r["name"].lower() != LOGIN.lower() and not r["fork"]),
        "STANDBY",
    )
    latest = latest.upper()
    if len(latest) > 22:
        latest = latest[:21] + "…"
    return f"CALLSIGN: {LOGIN.upper()}  ·  REPOS: {user['public_repos']}  ·  LATEST: {latest}"


def iss_status():
    try:
        data = fetch(ISS_API)
        lat, lon = float(data["latitude"]), float(data["longitude"])
        speed = f"  ·  {float(data['velocity']) / 3600:.2f} KM/S"
    except Exception:
        try:
            position = fetch(ISS_FALLBACK_API)["iss_position"]
            lat, lon = float(position["latitude"]), float(position["longitude"])
            speed = ""
        except Exception as error:
            print(f"::warning::ISS position unavailable: {error}")
            return "ISS: NO SIGNAL"
    now = datetime.now(timezone.utc)
    return (
        f"ISS: {abs(lat):.1f}°{'N' if lat >= 0 else 'S'} {abs(lon):.1f}°{'E' if lon >= 0 else 'W'}"
        f"{speed}  ·  SYNC: {now:%d %b %H:%M} UTC"
    ).upper()


def build_svg(photo, github, iss):
    nodes = [(1009, 251), (1173, 213), (875, 378), (1142, 378), (1009, 504), (844, 542)]
    glints = [(1294, 499), (1252, 544), (804, 218), (1128, 606), (1085, 590), (1072, 672)]
    pulses = "".join(
        f'<circle class="node" cx="{x}" cy="{y}" r="5" style="animation-delay:{i * .6:.1f}s"/>'
        for i, (x, y) in enumerate(nodes)
    )
    lights = "".join(
        f'<circle class="glint" cx="{x}" cy="{y}" r="9" style="animation-delay:{i * .9:.1f}s"/>'
        for i, (x, y) in enumerate(glints)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 40 1344 680" role="img" aria-label="Dhia Dhaifullah, Aerospace AI Engineer">
  <style>
    text {{ font-family: Inter, "Helvetica Neue", Helvetica, Arial, sans-serif; fill: #b6c2d1 }}
    .mono {{ font-family: ui-monospace, Menlo, Consolas, "DejaVu Sans Mono", monospace }}
    .node {{ fill: #bae6fd; opacity: .3; transform-box: fill-box; transform-origin: center; animation: node 3.6s ease-in-out infinite }}
    .glint {{ fill: url(#glow); opacity: .3; animation: glint 5.4s ease-in-out infinite }}
    .sweep {{ transform-origin: 1009px 378px; animation: orbit 24s linear infinite }}
    .live {{ animation: live 2.4s ease-in-out infinite }}
    .draw {{ animation: draw 9s ease-in-out infinite }}
    @keyframes node {{ 0%, 100% {{ opacity: .15; transform: scale(1) }} 50% {{ opacity: .9; transform: scale(1.5) }} }}
    @keyframes glint {{ 0%, 100% {{ opacity: 0 }} 50% {{ opacity: .9 }} }}
    @keyframes orbit {{ to {{ transform: rotate(360deg) }} }}
    @keyframes live {{ 0%, 100% {{ opacity: .35 }} 50% {{ opacity: 1 }} }}
    @keyframes draw {{
      0% {{ stroke-dasharray: 260; stroke-dashoffset: 260 }}
      40%, 90% {{ stroke-dasharray: 260; stroke-dashoffset: 0; opacity: 1 }}
      100% {{ stroke-dasharray: 260; stroke-dashoffset: 0; opacity: 0 }}
    }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important }} }}
  </style>
  <defs>
    <linearGradient id="fade"><stop stop-color="#040913"/><stop offset=".7" stop-color="#040913"/><stop offset="1" stop-color="#040913" stop-opacity="0"/></linearGradient>
    <radialGradient id="glow"><stop stop-color="#fff"/><stop offset=".25" stop-color="#ffe6b0" stop-opacity=".8"/><stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>
    <linearGradient id="tail" gradientUnits="userSpaceOnUse" x1="892" y1="176" x2="1009" y2="145"><stop stop-color="#7dd3fc" stop-opacity="0"/><stop offset="1" stop-color="#e0f2fe"/></linearGradient>
    <mask id="behind-panels" maskUnits="userSpaceOnUse" x="700" y="40" width="644" height="680">
      <rect x="700" y="40" width="644" height="680" fill="#fff"/>
      <path d="M746 244L806 213L966 312L914 346ZM1048 424L1100 384L1300 496L1252 550Z" fill="#000"/>
    </mask>
    <clipPath id="frame"><rect y="40" width="1344" height="680" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#frame)">
    <rect y="40" width="1344" height="680" fill="#040913"/>
    <image x="640" y="40" width="704" height="680" href="data:image/jpeg;base64,{photo}"/>
    <rect x="639" y="40" width="75" height="680" fill="url(#fade)"/>

    {lights}
    {pulses}
    <g mask="url(#behind-panels)">
      <g class="sweep">
        <path d="M892.5 176.2A233 233 0 0 1 1009 145" fill="none" stroke="url(#tail)" stroke-width="2.5"/>
        <circle cx="1009" cy="145" r="5" fill="#e0f2fe"/>
      </g>
    </g>

    <text x="77" y="222" font-size="21" letter-spacing="3" style="fill:#7dd3fc">DHIA DHAIFULLAH</text>
    <text x="77" y="284" font-size="50" textLength="600" style="fill:#fff">AEROSPACE AI ENGINEER</text>
    <text x="77" y="324" font-size="16" textLength="600">AUTONOMOUS SYSTEMS  ·  GUIDANCE, NAVIGATION &amp; CONTROL  ·  ORBITAL INTELLIGENCE</text>
    <text x="77" y="370" font-size="16" class="mono" font-style="italic" textLength="600">Per Aspera ad Astra — Engineering Intelligence for the Final Frontier</text>

    <path d="M77 404H677M77 440H677M77 476H677M77 512H677" stroke="#2b3a4e"/>
    <text x="77" y="428" font-size="15" textLength="600">DEEP LEARNING  //  COMPUTER VISION  //  ORBITAL MECHANICS  //  AUTONOMOUS GNC</text>
    <text x="77" y="464" font-size="15">{escape(github)}</text>
    <circle class="live" cx="82" cy="495" r="4" fill="#7dd3fc"/>
    <text x="96" y="500" font-size="15">{escape(iss)}</text>

    <g fill="none" stroke="#2b3a4e">
      <path d="M81 574H260M81 596H260M81 618H260M81 640H260M103 558V668M126 558V668M148 558V668M171 558V668M193 558V668M216 558V668M238 558V668"/>
      <path d="M69 662H267M81 674V552M263 659L267 662L263 665M78 556L81 552L84 556" stroke="#8b9bb0"/>
    </g>
    <g fill="none" stroke-width="1.5">
      <path class="draw" d="M81 574A112 88 0 0 1 193 662" stroke="#8b9bb0"/>
      <path class="draw" d="M81 662C112 602 168 574 260 566" stroke="#e2e8f0" style="animation-delay:.8s"/>
      <path class="draw" d="M81 662C120 592 180 586 249 628" stroke="#7dd3fc" style="animation-delay:1.6s"/>
    </g>
  </g>
</svg>
"""


def main():
    try:
        photo = base64.b64encode((ASSETS / "satellite.jpg").read_bytes()).decode()
        svg = build_svg(photo, github_status(), iss_status())
    except Exception as error:
        print(f"::warning::Could not update banner.svg: {error}")
        return True
    (ASSETS / "banner.svg").write_text(svg, encoding="utf-8")
    print("Updated banner.svg")
    return False


if __name__ == "__main__":
    sys.exit(main())
