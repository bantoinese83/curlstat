#!/usr/bin/env python3
"""
curlstat — curl timing visualizer
Pipe curl's write-out stats for beautiful terminal output.
Refactored with 2025 Best Practices.
"""

import sys
import re
import argparse
import shutil
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Tuple

# ─── Constants & ANSI Palette ───────────────────────────────────────────────
R = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"


def fg(n: int) -> str:
    return f"\033[38;5;{n}m"


def bg(n: int) -> str:
    return f"\033[48;5;{n}m"


C_DNS, C_TCP, C_TLS, C_TTFB, C_XFER = fg(39), fg(214), fg(141), fg(82), fg(220)
C_TOTAL, C_HEADER, C_DIM, C_LABEL, C_ACCENT = fg(196), fg(255), fg(240), fg(248), fg(51)
C_GOOD, C_WARN, C_BAD = fg(82), fg(214), fg(196)

BAR_FULL, BAR_EMPTY = "█", "░"
LINE_H, LINE_V = "─", "│"
CORNER_TL, CORNER_TR, CORNER_BL, CORNER_BR = "╭", "╮", "╰", "╯"


# ─── Domain Models ───────────────────────────────────────────────────────────
class Phase(Enum):
    DNS = ("DNS", C_DNS)
    TCP = ("TCP", C_TCP)
    TLS = ("TLS", C_TLS)
    TTFB = ("TTFB", C_TTFB)
    XFER = ("XFER", C_XFER)

    def __init__(self, label: str, color: str):
        self.label = label
        self.color = color


@dataclass(frozen=True)
class Timings:
    dns: float
    tcp: float
    tls: float
    ttfb: float
    xfer: float
    total: float

    @property
    def segments(self) -> List[Tuple[Phase, float]]:
        return [
            (Phase.DNS, self.dns),
            (Phase.TCP, self.tcp),
            (Phase.TLS, self.tls),
            (Phase.TTFB, self.ttfb),
            (Phase.XFER, self.xfer),
        ]


@dataclass(frozen=True)
class CurlData:
    url: str
    http_code: int
    content_type: str
    remote_ip: str
    remote_port: str
    local_ip: str
    size_download: float
    size_upload: float
    speed_download: float
    speed_upload: float
    num_redirects: int
    timings: Timings


# ─── Formatting Helpers ──────────────────────────────────────────────────────
def fmt_ms(ms: float) -> str:
    if ms < 1:
        return f"{ms * 1000:.0f}µs"
    return f"{ms:.1f}ms" if ms < 1000 else f"{ms / 1000:.2f}s"


def fmt_bytes(b: float) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"


def get_status_styles(code: int) -> Tuple[str, str]:
    if code < 300:
        return C_GOOD, bg(22)
    if code < 400:
        return C_WARN, bg(130)
    return C_BAD, bg(88)


def get_latency_grade(total_ms: float) -> Tuple[str, str]:
    if total_ms < 100:
        return C_GOOD, "FAST"
    if total_ms < 500:
        return C_WARN, "OK"
    return (C_WARN, "SLOW") if total_ms < 2000 else (C_BAD, "VERY SLOW")


# ─── Parsing ─────────────────────────────────────────────────────────────────
def parse_raw_input(text: str) -> Dict[str, str]:
    pattern = re.compile(r"^(\w+):\s+(.+)$")
    return {
        m.group(1): m.group(2).strip()
        for line in text.splitlines()
        if (m := pattern.match(line.strip()))
    }


def build_curl_data(raw: Dict[str, str]) -> CurlData:
    def ms(key: str) -> float:
        return float(raw.get(key, 0)) * 1000

    dns_ms = ms("dns_resolution")
    tcp_ms = ms("tcp_connect") - dns_ms
    tls_ms = max(0, ms("tls_handshake") - ms("tcp_connect"))
    ttfb_ms = ms("ttfb") - (ms("tls_handshake") if tls_ms > 0 else ms("tcp_connect"))
    total_ms = ms("total")
    xfer_ms = total_ms - ms("ttfb")

    return CurlData(
        url=raw.get("url_effective", "—"),
        http_code=int(raw.get("http_code", 0)),
        content_type=raw.get("content_type", "—").split(";")[0],
        remote_ip=raw.get("remote_ip", "—"),
        remote_port=raw.get("remote_port", "—"),
        local_ip=raw.get("local_ip", "—"),
        size_download=float(raw.get("size_download", 0)),
        size_upload=float(raw.get("size_upload", 0)),
        speed_download=float(raw.get("speed_download", 0)),
        speed_upload=float(raw.get("speed_upload", 0)),
        num_redirects=int(raw.get("num_redirects", 0)),
        timings=Timings(
            max(0, dns_ms),
            max(0, tcp_ms),
            max(0, tls_ms),
            max(0, ttfb_ms),
            max(0, xfer_ms),
            total_ms,
        ),
    )


# ─── Drawing Components ──────────────────────────────────────────────────────
def draw_box(lines: List[str], width: int, title: str) -> str:
    inner = width - 2
    t_str = f" {title} "
    lpad = (inner - len(t_str)) // 2
    rpad = inner - len(t_str) - lpad
    header = f"{C_DIM}{CORNER_TL}{LINE_H * lpad}{R}{BOLD}{C_ACCENT}{t_str}{R}{C_DIM}{LINE_H * rpad}{CORNER_TR}{R}"

    body = []
    for line in lines:
        raw_len = len(re.sub(r"\033\[[^m]*m", "", line))
        body.append(
            f"{C_DIM}{LINE_V}{R} {line}{' ' * (inner - 2 - raw_len)} {C_DIM}{LINE_V}{R}"
        )

    footer = f"{C_DIM}{CORNER_BL}{LINE_H * inner}{CORNER_BR}{R}"
    return "\n".join([header, *body, footer])


def build_visuals(data: CurlData, width: int) -> List[str]:
    lines = []
    # Header line
    sc, sbg = get_status_styles(data.http_code)
    lc, grade = get_latency_grade(data.timings.total)
    lines.append(
        f"{sbg}{BOLD} {data.http_code} {R}  {BOLD}{C_HEADER}{data.url[: width - 35]}{R}  {lc}{BOLD}[{grade}]{R}"
    )
    lines.append("")

    # Timeline Bar
    bar_width = width - 6
    active_phases = [(p, v) for p, v in data.timings.segments if v > 0.1]
    bar = "".join(
        [
            f"{p.color}{BAR_FULL * max(1, round(v / data.timings.total * bar_width))}{R}"
            for p, v in active_phases
        ]
    )
    lines.append(f" {bar}")
    lines.append("")

    legend = "  ".join(
        [
            f"{p.color}■{R} {C_LABEL}{p.label}{R} {C_DIM}{fmt_ms(v)}{R}"
            for p, v in active_phases
        ]
    )
    lines.append(f" {legend}")
    lines.append("")

    # Breakdown Table
    lines.append(f"{BOLD}{C_HEADER}Phase Breakdown{R}")
    lines.append(f"{C_DIM}{LINE_H * (width - 6)}{R}")

    cumulative = 0.0
    for p, v in active_phases:
        pct = (v / data.timings.total) * 100
        cumulative += v
        bar_seg = f"{p.color}{BAR_FULL * round(pct / 100 * 40)}{C_DIM}{'░' * (40 - round(pct / 100 * 40))}{R}"
        lines.append(
            f"{p.color}{p.label:<6}{R} {bar_seg}  {C_LABEL}{fmt_ms(v):>8}{R}  {C_DIM}{pct:5.1f}%{R}  {C_DIM}@{fmt_ms(cumulative)}{R}"
        )

    lines.append(f"{C_DIM}{LINE_H * (width - 6)}{R}")
    lines.append(
        f"{'TOTAL':<6} {' ' * 40}  {BOLD}{C_TOTAL}{fmt_ms(data.timings.total):>8}{R}  {C_DIM}100.0%{R}"
    )
    lines.append("")

    # Info Grid
    lines.append(f"{BOLD}{C_HEADER}Connection Details{R}")
    lines.append(f"{C_DIM}{LINE_H * (width - 6)}{R}")

    def kv(k, v):
        return f"{C_LABEL}{k:<14}{R} {C_ACCENT}{v}{R}"

    grid = [
        (
            kv("Remote", f"{data.remote_ip}:{data.remote_port}"),
            kv("Downloaded", fmt_bytes(data.size_download)),
        ),
        (
            kv("Local", data.local_ip),
            kv("DL Speed", f"{fmt_bytes(data.speed_download)}/s"),
        ),
        (kv("Type", data.content_type), kv("Redirects", str(data.num_redirects))),
    ]

    for c1, c2 in grid:
        lines.append(f" {c1:<45} {c2}")

    return lines


# ─── Main ─────────────────────────────────────────────────────────────────────
CURL_FORMAT = """dns_resolution: %{time_namelookup}\ntcp_connect: %{time_connect}\ntls_handshake: %{time_appconnect}\nttfb: %{time_starttransfer}\ntotal: %{time_total}\nhttp_code: %{http_code}\nsize_download: %{size_download}\nsize_upload: %{size_upload}\nspeed_download: %{speed_download}\nspeed_upload: %{speed_upload}\nnum_redirects: %{num_redirects}\nremote_ip: %{remote_ip}\nremote_port: %{remote_port}\nlocal_ip: %{local_ip}\nurl_effective: %{url_effective}\ncontent_type: %{content_type}\n"""


def main():
    parser = argparse.ArgumentParser(
        description="curlstat — visualize curl timing statistics"
    )
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--print-format", action="store_true")
    args = parser.parse_args()

    if args.print_format:
        print(CURL_FORMAT)
        return

    raw_text = (
        """dns_resolution: 0.02\ntcp_connect: 0.05\ntls_handshake: 0.12\nttfb: 0.25\ntotal: 0.32\nhttp_code: 200\nsize_download: 45000\nspeed_download: 150000\nremote_ip: 93.184.216.34\nremote_port: 443\nurl_effective: https://example.com\n"""
        if args.demo
        else sys.stdin.read()
    )

    if not raw_text.strip():
        print(f"\n{C_BAD}No input. Usage: curl -w @curl-format.txt ... | curlstat{R}\n")
        sys.exit(1)

    data = build_curl_data(parse_raw_input(raw_text))
    width = min(shutil.get_terminal_size((100, 24)).columns, 110)

    print("\n" + draw_box(build_visuals(data, width), width, "◈ curlstat") + "\n")


if __name__ == "__main__":
    main()
