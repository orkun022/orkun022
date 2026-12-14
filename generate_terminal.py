import argparse
import html
import json
import os
import urllib.request
from datetime import date, datetime, time, timezone
from pathlib import Path
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

# ================= AYARLAR =================
USERNAME = "orkun022"
BIRTH_DATE = os.getenv("TERMINAL_BIRTH_DATE", "")  # YYYY-MM-DD
BIRTH_TIMEZONE = "Europe/Istanbul"
DISPLAY_NAME = f"{USERNAME}@github"
OS_INFO = "Linux"
HOST_INFO = "GitHub Actions"
SHELL_INFO = "Bash"
IDE_INFO = ""
LANGUAGES = "Python, JavaScript, C++"
ACCENT_COLOR = "#22c55e"
# ===========================================

ASCII_ART = (
    r"        .---.        ",
    r"       /     \       ",
    r"      | () () |      ",
    r"       \  ^  /       ",
    r"        |||||        ",
    r"       /|||||\       ",
    r"      //|||||\\      ",
    r"     // ||||| \\     ",
    r"    (\_/|||||\_/ )   ",
    r"       /     \       ",
    r"      /_______\      ",
    r"     [ LINUX DEV ]   ",
)


def get_github_stats(username):
    api_url = os.getenv("GITHUB_API_URL", "https://api.github.com")
    headers = {"User-Agent": "GitHub-Profile-Terminal", "Accept": "application/vnd.github+json"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    user_url = f"{api_url}/users/{username}"
    with urllib.request.urlopen(urllib.request.Request(user_url, headers=headers), timeout=15) as response:
        user = json.load(response)

    stars = 0
    page = 1
    while True:
        url = f"{user_url}/repos?type=owner&per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=15) as response:
            repos = json.load(response)
        stars += sum(repo["stargazers_count"] for repo in repos if not repo["fork"] and not repo["private"])
        if len(repos) < 100:
            break
        page += 1
    return user["public_repos"], stars, user["followers"]


def calculate_uptime(birth_date, now):
    if not birth_date:
        return "Not configured"

    birthday = date.fromisoformat(birth_date)
    local_zone = ZoneInfo(BIRTH_TIMEZONE)
    today = now.astimezone(local_zone).date()
    if birthday > today:
        raise ValueError("TERMINAL_BIRTH_DATE must not be in the future")

    years = today.year - birthday.year
    if (today.month, today.day) < (birthday.month, birthday.day):
        years -= 1
    anniversary_year = birthday.year + years
    # March 1 is the anniversary of February 29 in non-leap years.
    try:
        anniversary = birthday.replace(year=anniversary_year)
    except ValueError:
        anniversary = date(anniversary_year, 3, 1)

    midnight = datetime.combine(anniversary, time.min, tzinfo=local_zone)
    elapsed = now - midnight.astimezone(timezone.utc)
    hours, seconds = divmod(elapsed.seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{years}y {elapsed.days}d {hours:02d}:{minutes:02d}:{seconds:02d}"


def snapshot_is_current(svg_path, stats_lines, now):
    namespaces = {"svg": "http://www.w3.org/2000/svg"}
    try:
        text_elements = ElementTree.parse(svg_path).findall("svg:text", namespaces)
    except (FileNotFoundError, ElementTree.ParseError):
        return False

    current_values = {
        element.text: element.findtext("svg:tspan", namespaces=namespaces)
        for element in text_elements
    }
    last_sync = current_values.get("Last Sync: ") or ""
    return last_sync.startswith(f"{now.date().isoformat()} ") and all(
        current_values.get(f"{label}: ") == value for label, value in stats_lines
    )


def generate_svg(if_stats_changed=False):
    repos, stars, followers = get_github_stats(USERNAME)
    stats_lines = (
        ("Packages", f"{repos} (public repos)"),
        ("Stars", f"{stars} ★ | {followers} followers"),
    )
    svg_path = Path(__file__).with_name("terminal.svg")
    now = datetime.now(timezone.utc)
    if if_stats_changed and snapshot_is_current(svg_path, stats_lines, now):
        return

    display_name = html.escape(DISPLAY_NAME)
    lines = [
        ("OS", OS_INFO),
        ("Host", HOST_INFO),
        ("Uptime", calculate_uptime(BIRTH_DATE, now)),
        *stats_lines,
        ("Shell", SHELL_INFO),
        ("Editor", IDE_INFO),
        ("Languages", LANGUAGES),
        ("Last Sync", now.strftime("%Y-%m-%d %H:%M:%S UTC")),
    ]
    ascii_svg = "\n  ".join(
        f'<text x="35" y="{85 + index * 22}" class="ascii" xml:space="preserve">{html.escape(line)}</text>'
        for index, line in enumerate(ASCII_ART)
    )
    info_svg = "\n  ".join(
        f'<text x="310" y="{130 + index * 23}" class="key">{label}: '
        f'<tspan class="value">{html.escape(value)}</tspan></text>'
        for index, (label, value) in enumerate((label, value) for label, value in lines if value)
    )
    cmd = "neofetch --live"
    svg = f"""<svg width="840" height="430" viewBox="0 0 840 430" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title">
  <title id="title">Live Linux Terminal for {display_name}</title>
  <style>
    text {{ font-family: 'Fira Code', 'JetBrains Mono', Consolas, monospace; font-size: 14px; }}
    .title-text {{ font-size: 13px; fill: #8b949e; }}
    .ascii, .header, .key {{ fill: {ACCENT_COLOR}; font-weight: bold; }}
    .ascii {{ font-size: 15px; }}
    .header {{ font-size: 16px; }}
    .value {{ fill: #e6edf3; font-weight: normal; }}
    .muted {{ fill: #484f58; }}
    .prompt, .cursor {{ fill: {ACCENT_COLOR}; }}
    .cursor {{ animation: blink 1.1s step-end infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ .cursor {{ animation: none; }} }}
  </style>
  <rect x="1" y="1" width="838" height="428" rx="10" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
  <path d="M 1 11 Q 1 1 11 1 L 829 1 Q 839 1 839 11 L 839 38 L 1 38 Z" fill="#161b22"/>
  <line x1="1" y1="38" x2="839" y2="38" stroke="#30363d"/>
  <circle cx="22" cy="19" r="6" fill="#ff5f56"/>
  <circle cx="42" cy="19" r="6" fill="#ffbd2e"/>
  <circle cx="62" cy="19" r="6" fill="#27c93f"/>
  <text x="420" y="24" text-anchor="middle" class="title-text">{display_name}: ~ ({html.escape(SHELL_INFO.lower())})</text>
  {ascii_svg}
  <text x="310" y="85" class="header">{display_name}</text>
  <text x="310" y="107" class="muted">-------------------------</text>
  {info_svg}
  <text x="35" y="405" class="prompt">{display_name}:~$ <tspan class="value">{cmd}</tspan></text>
  <rect x="{41 + round((len(DISPLAY_NAME) + 4 + len(cmd)) * 8.43)}" y="392" width="9" height="16" id="terminal-cursor" class="cursor"/>
</svg>
"""
    svg_path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the profile terminal SVG.")
    parser.add_argument("--if-stats-changed", action="store_true", help="Skip generation when today’s snapshot already has the current GitHub stats.")
    args = parser.parse_args()
    generate_svg(if_stats_changed=args.if_stats_changed)
