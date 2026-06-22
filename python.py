import os
import platform
import sys
import getpass
import socket
import time
import re
import argparse
import subprocess
import shutil
from datetime import timedelta
import psutil

# ── ANSI ────────────────────────────────────────────────────────────────────
RESET   = "\033[0m"
BOLD    = "\033[1m"
BLUE    = "\033[34m"
CYAN    = "\033[36m"
GREEN   = "\033[32m"
MAGENTA = "\033[35m"
RED     = "\033[31m"
YELLOW  = "\033[33m"
WHITE   = "\033[37m"

ANSI_RE = re.compile(r'\033\[[0-9;]*m')

FASTFETCH = shutil.which("fastfetch")


# ── LOGO via fastfetch ───────────────────────────────────────────────────────

def ansi_visible_len(line):
    return len(ANSI_RE.sub("", line))


def ansi_slice(line, max_visible):
    """Slice line to max_visible visible chars, preserving ANSI escapes."""
    result = []
    vis = 0
    i = 0
    while i < len(line):
        if line[i] == '\x1b' and i + 1 < len(line) and line[i+1] == '[':
            j = i + 2
            while j < len(line) and line[j] not in 'ABCDEFGHJKSTfmnsulh':
                j += 1
            result.append(line[i:j+1])
            i = j + 1
        else:
            if vis >= max_visible:
                break
            result.append(line[i])
            vis += 1
            i += 1
    return ''.join(result)


def run_fastfetch(extra_args):
    cmd = [FASTFETCH, "--pipe", "false", "--logo-print-remaining", "true"] + extra_args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
    raw = r.stdout.replace('\x1b[?7l', '').replace('\x1b[?7h', '')
    return raw.splitlines()


def get_logo_lines(distro_override=None, small=False):
    """
    Extract logo by running fastfetch twice:
      1. Normal run  → logo + info merged per line
      2. --logo none → info only, tells us exactly how wide each info line is
    The logo width = full line visible width - info visible width.
    """
    if not FASTFETCH:
        return _generic_logo()

    try:
        logo_args = []
        if small:
            logo_args += ["--logo-size", "small"]
        if distro_override:
            logo_args += ["--logo", distro_override]

        full_lines = run_fastfetch(logo_args)
        info_lines = run_fastfetch(["--logo", "none"])

        # Find logo width: on lines that have both logo and info,
        # full_visible_len = logo_width + info_visible_len
        # Use the most common difference as the logo width
        from collections import Counter
        widths = Counter()
        for full, info in zip(full_lines, info_lines):
            flen = ansi_visible_len(full)
            ilen = ansi_visible_len(info)
            if flen > ilen and ilen > 0:
                widths[flen - ilen] += 1

        if not widths:
            return _generic_logo()

        logo_width = widths.most_common(1)[0][0]

        logo_lines = [ansi_slice(line, logo_width) for line in full_lines]

        # Strip trailing blank lines
        while logo_lines and ANSI_RE.sub("", logo_lines[-1]).strip() == "":
            logo_lines.pop()

        return logo_lines if logo_lines else _generic_logo()

    except Exception:
        pass

    return _generic_logo()


def _generic_logo():
    return [
        f"{BLUE}    .---.    ",
        f"{BLUE}   /     \\   ",
        f"{BLUE}  | {MAGENTA}() (){BLUE}  |  ",
        f"{BLUE}  |  {MAGENTA}___  {BLUE} |  ",
        f"{BLUE}   \\ {MAGENTA}---{BLUE}  /   ",
        f"{BLUE}    '---'    ",
    ]


# ── HELPERS ──────────────────────────────────────────────────────────────────

def parse_os_release():
    data = {}
    try:
        with open("/etc/os-release") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, _, v = line.partition("=")
                    data[k] = v.strip('"').strip("'")
    except Exception:
        pass
    return data


def get_uptime():
    try:
        secs = int(time.time() - psutil.boot_time())
        return str(timedelta(seconds=secs))
    except Exception:
        return "Unknown"


def get_size(b):
    return f"{b / 1024**3:.2f} GiB"


def get_shell():
    s = os.environ.get("SHELL", "")
    return os.path.basename(s) if s else "Unknown"


def get_de_wm():
    for var in ("XDG_CURRENT_DESKTOP", "DESKTOP_SESSION", "WAYLAND_DISPLAY", "DISPLAY"):
        val = os.environ.get(var)
        if val:
            return val
    return "TTY"


def get_terminal():
    for var in ("TERM_PROGRAM", "TERMINAL", "TERM"):
        val = os.environ.get(var)
        if val:
            return val
    return "Unknown"


def get_packages():
    counts = []
    managers = {
        "pacman": ["pacman", "-Qq"],
        "dpkg":   ["dpkg-query", "-f", ".\n", "-W"],
        "rpm":    ["rpm", "-qa"],
        "nix":    ["nix-env", "-qa", "--installed"],
        "flatpak":["flatpak", "list"],
    }
    for name, cmd in managers.items():
        if shutil.which(cmd[0]):
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=5).decode()
                count = len([l for l in out.splitlines() if l.strip()])
                if count:
                    counts.append(f"{count} ({name})")
            except Exception:
                pass
    return ", ".join(counts) if counts else "Unknown"


def get_cpu():
    try:
        name  = platform.processor() or "Unknown"
        cores = psutil.cpu_count(logical=False)
        freq  = psutil.cpu_freq()
        freq_str = f" @ {freq.max/1000:.2f} GHz" if freq else ""
        return f"{name} ({cores}){freq_str}"
    except Exception:
        return "Unknown"


def get_gpu():
    try:
        out = subprocess.check_output(
            ["lspci", "-mm"], stderr=subprocess.DEVNULL, timeout=5
        ).decode()
        gpus = []
        for line in out.splitlines():
            if "VGA" in line or "3D" in line or "Display" in line:
                # grab the quoted fields: slot, class, vendor, device
                parts = re.findall(r'"([^"]*)"', line)
                if len(parts) >= 4:
                    gpus.append(f"{parts[2]} {parts[3]}")
                elif len(parts) >= 2:
                    gpus.append(parts[-1])
        return ", ".join(gpus) if gpus else "Unknown"
    except Exception:
        return "Unknown"


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "Unknown"


def get_disk():
    try:
        d = psutil.disk_usage("/")
        return f"{get_size(d.used)} / {get_size(d.total)}"
    except Exception:
        return "Unknown"


def color_blocks():
    s = ""
    for i in range(40, 48):
        s += f"\033[{i}m   "
    return s + RESET


# ── INFO GATHER ───────────────────────────────────────────────────────────────

def gather_info():
    osdata  = parse_os_release()
    user    = getpass.getuser()
    host    = socket.gethostname()
    pretty  = osdata.get("PRETTY_NAME") or osdata.get("NAME") or platform.system()

    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        "title":    f"{BOLD}{CYAN}{user}{RESET}@{BOLD}{CYAN}{host}{RESET}",
        "sep":      "-" * (len(user) + len(host) + 1),
        "OS":       pretty,
        "Host":     platform.node(),
        "Kernel":   platform.release(),
        "Uptime":   get_uptime(),
        "Packages": get_packages(),
        "Shell":    get_shell(),
        "DE/WM":    get_de_wm(),
        "Terminal": get_terminal(),
        "CPU":      get_cpu(),
        "GPU":      get_gpu(),
        "Memory":   f"{get_size(mem.used)} / {get_size(mem.total)}",
        "Swap":     f"{get_size(swap.used)} / {get_size(swap.total)}",
        "Disk":     get_disk(),
        "Local IP": get_local_ip(),
    }


# ── RENDER ───────────────────────────────────────────────────────────────────

def build_details(info, accent):
    A = accent
    rows = [
        info["title"],
        info["sep"],
        f"{BOLD}{A}OS{RESET}:        {info['OS']}",
        f"{BOLD}{A}Host{RESET}:      {info['Host']}",
        f"{BOLD}{A}Kernel{RESET}:    {info['Kernel']}",
        f"{BOLD}{A}Uptime{RESET}:    {info['Uptime']}",
        f"{BOLD}{A}Packages{RESET}: {info['Packages']}",
        f"{BOLD}{A}Shell{RESET}:     {info['Shell']}",
        f"{BOLD}{A}DE/WM{RESET}:     {info['DE/WM']}",
        f"{BOLD}{A}Terminal{RESET}: {info['Terminal']}",
        f"{BOLD}{A}CPU{RESET}:       {info['CPU']}",
        f"{BOLD}{A}GPU{RESET}:       {info['GPU']}",
        f"{BOLD}{A}Memory{RESET}:    {info['Memory']}",
        f"{BOLD}{A}Swap{RESET}:      {info['Swap']}",
        f"{BOLD}{A}Disk{RESET}:      {info['Disk']}",
        f"{BOLD}{A}Local IP{RESET}: {info['Local IP']}",
    ]
    return rows


ACCENT_MAP = {
    "arch": CYAN, "artix": CYAN, "endeavouros": MAGENTA,
    "ubuntu": RED, "linuxmint": GREEN, "pop": CYAN,
    "debian": RED, "kali": BLUE, "fedora": BLUE,
    "nixos": BLUE, "gentoo": MAGENTA, "manjaro": GREEN,
    "cachyos": CYAN, "garuda": MAGENTA, "void": GREEN,
    "opensuse": GREEN, "alpine": BLUE, "slackware": BLUE,
}


def get_accent(distro_override=None):
    osdata = parse_os_release()
    key = (distro_override or osdata.get("ID", "")).lower()
    # try ID_LIKE fallback
    if key not in ACCENT_MAP:
        for k in osdata.get("ID_LIKE", "").lower().split():
            if k in ACCENT_MAP:
                return ACCENT_MAP[k]
    return ACCENT_MAP.get(key, CYAN)


def display_fetch(distro_override=None, small=False):
    logo_lines = get_logo_lines(distro_override, small)
    accent     = get_accent(distro_override)
    info       = gather_info()
    details    = build_details(info, accent)

    logo_width = max((len(ANSI_RE.sub("", l)) for l in logo_lines), default=0) + 2
    max_lines  = max(len(logo_lines), len(details))

    print()
    for i in range(max_lines):
        raw_logo  = logo_lines[i] if i < len(logo_lines) else ""
        vis_len   = len(ANSI_RE.sub("", raw_logo))
        pad       = " " * (logo_width - vis_len)
        detail    = details[i] if i < len(details) else ""
        print(f"  {raw_logo}{pad}  {detail}")

    print()
    print("  " + " " * logo_width + "  " + color_blocks())
    print()


# ── MAIN ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="pyfetch — system info tool")
    parser.add_argument(
        "--logo", metavar="DISTRO", default=None,
        help="override logo (any fastfetch-supported distro name)",
    )
    parser.add_argument(
        "--small", action="store_true",
        help="use small logo variant",
    )
    args = parser.parse_args()

    if not FASTFETCH:
        print(f"{YELLOW}warning:{RESET} fastfetch not found, using fallback logo")

    display_fetch(distro_override=args.logo, small=args.small)
