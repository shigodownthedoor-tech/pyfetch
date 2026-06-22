# pyfetch

A small Python system-info fetcher inspired by fastfetch/neofetch. pyfetch prints a logo (from fastfetch when available) alongside system information (OS, kernel, uptime, packages, shell, DE/WM, terminal, CPU, GPU, memory, swap, disk, local IP, etc.) in a colorful, ANSI-terminal-friendly layout.

## Features

- Uses fastfetch (when available) to extract a distro logo and color accents.
- Falls back to a built-in ASCII logo when fastfetch is not found.
- Gathers system info via Python stdlib + psutil.
- Attempts to detect package counts from several package managers (pacman, dpkg, rpm, nix, flatpak).
- Detects GPU via `lspci` output when available.
- CLI options to override logo and use a smaller logo variant.

## Quick note about the source

- Source code: https://github.com/shigodownthedoor-tech/pyfetch/blob/main/pyfetch.py


## Requirements

- Python 3.8+ (preferably your system Python)
- python psutil package (required)
  - On Arch/Manjaro: `sudo pacman -S python-psutil`
  - Debian/Ubuntu: `sudo apt install python3-psutil`
  - Fedora: `sudo dnf install python3-psutil`
  - openSUSE: `sudo zypper install python3-psutil`
  - Alpine: `sudo apk add py3-psutil`
  - Or via pip: `pip3 install psutil`
- Optional but recommended:
  - fastfetch (for distro logos)
  - lspci (part of pciutils) for GPU detection
  - package manager CLIs (pacman/dpkg/rpm/nix/flatpak) if you want accurate package counts

## Installation

1. Ensure Python 3 is installed.
2. Install psutil (example for Arch):

   ```sh
   sudo pacman -S python-psutil
   ```

   Or with pip:

   ```sh
   pip3 install psutil
   ```
3. (Optional) Install fastfetch to get distro logos:
   - Follow your distro instructions to install fastfetch, or build from source.
4. Place `pyfetch.py` somewhere on your PATH, or run it directly:

```sh
python3 pyfetch.py
```

Or make executable:

```sh
chmod +x pyfetch.py
./pyfetch.py
```

## Usage

- Basic:

```sh
python3 pyfetch.py
```

- With options:

```sh
python3 pyfetch.py --logo arch   # override logo to the "arch" logo (fastfetch must be installed)
python3 pyfetch.py --small       # use the small logo variant
```

## CLI options

- `--logo DISTRO`    Override the logo name used by fastfetch (if installed)
- `--small`          Use the small logo variant

## What it prints

- A left-aligned ASCII/distro logo and, on the right, a list of:
  - username@hostname (title)
  - OS, Host, Kernel, Uptime
  - Packages (counts per detected package manager)
  - Shell, DE/WM, Terminal
  - CPU, GPU
  - Memory, Swap, Disk usage
  - Local IP
- A small color-block legend printed below the details.

## How it works (high level)

- If fastfetch is available, pyfetch runs it twice:
  1) once to get the combined logo+info lines, and
  2) once with `--logo none` to get info-only lines.
  By comparing visible widths of each line, it computes the logo width and extracts only the logo portion while preserving ANSI escapes.
- If fastfetch is not available or the extraction fails, a small built-in ASCII logo is used.
- The script uses `psutil` to collect CPU, memory, swap, and disk stats, and various shell/env variables to detect shell, desktop, and terminal.
- GPU detection is done by parsing `lspci -mm` output and matching VGA/3D/Display entries.

## Optional / additional dependencies

- fastfetch — for distro logos and nicer visuals.
- pciutils (`lspci`) — used to detect GPU vendor names.
- package manager CLIs — to get accurate package counts, the script runs the detected pm's query command.

## Troubleshooting

- Warning: "fastfetch not found, using fallback logo"
  - This means fastfetch is not installed. Install fastfetch or ignore — the script will use an ASCII fallback logo.
- GPU shows "Unknown"
  - Ensure `lspci` (pciutils) is installed and available on PATH.
- Package counts are "Unknown"
  - The script queries available package manager tools (pacman, dpkg-query, rpm, nix-env, flatpak). If none are found or time out, counts will be unknown.
- Local IP is "Unknown"
  - The script opens a UDP socket to 8.8.8.8 to determine the outbound interface. In restricted or containerized environments this may fail.

## Contributing

- Bug reports and PRs welcome. When reporting:
  - Include platform/distro and Python version.
  - Include output of running the script with `--small` and without fastfetch if possible.
  - If you add features, keep optional system tool usage non-fatal (the script tries to degrade gracefully).

## License

- Add your chosen license here (e.g., MIT). If you want, use the MIT license and include a LICENSE file.

## Author

- Your name or handle here.

## Example

- Run:

```sh
python3 pyfetch.py --logo arch --small
```

- Expected behavior:
  - If fastfetch is installed and supports "arch", the arch logo prints on the left and system details on the right.
  - If fastfetch is missing, you'll see the fallback ASCII logo and a warning about fastfetch.

Enjoy! If you want, I can:
- Insert this README into your repository (you can provide the repo owner/name and I will create the file).
- Add a LICENSE file.
- Produce a small release-ready README (shorter) or expand any section.
