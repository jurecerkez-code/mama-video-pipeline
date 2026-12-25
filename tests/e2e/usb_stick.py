"""POSTAVLJANJE.md, part 1 a) and b), on a virtual computer: the stick Rufus makes, with autoinstall.yaml copied onto it, turns an empty
computer into the Ubuntu that setup.sh wants. Nobody helps but the keys Jure presses, on the keyboard he has, and the screen is read
the way he reads it.

    python tests/e2e/usb_stick.py <folder>       Linux with KVM (GitHub's machines have it), qemu, OVMF, tesseract and sshpass; 15 minutes

What a virtual computer cannot show: the key that opens the choice of the drive on that laptop, and its Wi-Fi.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASES = "https://releases.ubuntu.com/24.04/"
PASSWORD = "mama-zagreb-2026"           # y, z and - lie elsewhere on a Croatian keyboard than on an American one
SHIFT = {"?": "shift-minus", "_": "shift-slash", "@": "altgr-v", "/": "shift-7"}


def run(*cmd, **kw) -> str:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd))[:200]} ended with {r.returncode}: {(r.stdout + r.stderr)[-800:]}")
    return r.stdout


def image(work: Path) -> Path:
    """The newest live server image of 24.04, checked against Ubuntu's own list."""
    rows = re.findall(r"(\w{64}) \*(ubuntu-24\.04[\d.]*-live-server-amd64\.iso)", urllib.request.urlopen(RELEASES + "SHA256SUMS").read().decode())
    want, name = max(rows, key=lambda r: [int(x) for x in re.findall(r"\d+", r[1])])
    iso = work / name
    if not iso.exists():
        run("curl", "-fsSL", "-o", iso, RELEASES + name)
    h = hashlib.sha256()
    with open(iso, "rb") as f:
        while part := f.read(1 << 22):
            h.update(part)
    assert h.hexdigest() == want, f"{name} is not what Ubuntu published"
    print(name)
    return iso


def stick(work: Path, iso: Path) -> Path:
    """What Rufus writes in ISO mode: one FAT32 partition with the files of the image on it. Then Jure's one copy."""
    img, a, b = work / "stick.img", work / "iso", work / "usb"
    a.mkdir(exist_ok=True), b.mkdir(exist_ok=True)
    run("truncate", "-s", "8G", img)
    run("sfdisk", img, input="label: dos\nstart=2048, type=c, bootable\n")
    loop = run("sudo", "losetup", "--find", "--show", "--partscan", img).strip()
    run("sudo", "mkfs.vfat", "-F", "32", "-n", "UBUNTU", loop + "p1")
    run("sudo", "mount", "-o", "loop,ro", iso, a)
    run("sudo", "mount", "-o", f"uid={run('id', '-u').strip()}", loop + "p1", b)
    run("rsync", "-r", "--no-links", f"{a}/", f"{b}/")
    shutil.copyfile(ROOT / "server/deploy/autoinstall.yaml", b / "autoinstall.yaml")
    assert (b / "casper").is_dir(), "autoinstall.yaml must lie next to the folder casper"
    run("sudo", "umount", a), run("sudo", "umount", b), run("sudo", "losetup", "-d", loop)
    return img


class Laptop:
    """A used computer: UEFI, an SSD, a larger old hard disk with somebody's files, a network cable, a Croatian keyboard."""

    def __init__(self, work: Path, usb: Path):
        self.work, self.n, self.t0, self.said = work, 0, time.monotonic(), ""
        run("qemu-img", "create", "-q", "-f", "qcow2", work / "disk.qcow2", "120G")
        run("truncate", "-s", "500G", work / "old.img")
        run("sfdisk", work / "old.img", input="label: gpt\nsize=400G, name=slike\n")
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", work / "vars.fd")
        self.sock = work / "monitor"
        self.proc = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35,accel=kvm:tcg", "-cpu", "max", "-smp", "4", "-m", "6000", "-display", "none", "-vga", "std",
            "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd", "-drive", f"if=pflash,format=raw,file={work / 'vars.fd'}",
            "-drive", f"if=none,id=disk,format=qcow2,file={work / 'disk.qcow2'}", "-device", "nvme,drive=disk,serial=laptop",
            "-drive", f"if=none,id=old,format=raw,file={work / 'old.img'}", "-device", "ide-hd,drive=old,rotation_rate=7200",
            "-device", "qemu-xhci", "-drive", f"if=none,id=usb,format=raw,file={usb}", "-device", "usb-storage,drive=usb,id=stick,removable=on",
            "-device", "usb-kbd", "-nic", "user,model=e1000e,hostfwd=tcp:127.0.0.1:2222-:22", "-monitor", f"unix:{self.sock},server,nowait"])
        while not self.sock.exists():
            time.sleep(0.2)

    def tell(self, line: str) -> str:
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(str(self.sock))
            s.settimeout(5)
            got = b""
            while not got.endswith(b"(qemu) "):
                got += s.recv(65536)
            s.sendall(line.encode() + b"\n")
            got = b""
            while not got.endswith(b"(qemu) "):
                got += s.recv(65536)
        return got.decode("utf-8", "replace")

    def screen(self) -> str:
        """What stands on the screen; a picture of every new one stays in <folder>/shots."""
        ppm = self.work / "now.ppm"
        self.tell(f"screendump {ppm}")
        time.sleep(0.3)
        run("convert", ppm, "-resize", "200%", "-colorspace", "Gray", self.work / "now.png")
        text = subprocess.run(["tesseract", str(self.work / "now.png"), "-", "--psm", "6"], capture_output=True, text=True).stdout
        words = re.sub(r"[^A-Za-z0-9]", "", text)              # a cursor that blinks is not a new screen
        if words != self.said:
            self.said, self.n = words, self.n + 1
            (self.work / "shots").mkdir(exist_ok=True)
            run("convert", ppm, self.work / "shots" / f"{self.n:03d}-{time.monotonic() - self.t0:05.0f}s.png")
        return text

    def until(self, what: str, seconds: float, *others: str) -> str:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            text = self.screen()
            for w in (what, *others):
                if re.search(w, text, re.I | re.S):
                    print(f"[{time.monotonic() - self.t0:5.0f} s] {w}", flush=True)
                    return w
            time.sleep(3)
        raise SystemExit(f"waited {seconds:.0f} s for: {what}\n--- the screen says\n{text}")

    def press(self, *keys: str) -> None:
        for k in keys:
            self.tell(f"sendkey {k}")
            time.sleep(0.15)

    def type(self, text: str) -> None:
        swap = {"z": "y", "y": "z", "-": "slash", " ": "spc", ".": "dot"}
        self.press(*(SHIFT.get(c) or swap.get(c.lower(), c.lower()) if not c.isupper() else "shift-" + swap.get(c.lower(), c.lower()) for c in text))


def ssh(line: str) -> str:
    return subprocess.run(["sshpass", "-p", PASSWORD, "ssh", "-p", "2222", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o",
                           "ConnectTimeout=10", "-o", "LogLevel=ERROR", "jure@127.0.0.1", line], capture_output=True, text=True).stdout


def main() -> int:
    work = Path(sys.argv[1]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    pc = Laptop(work, stick(work, image(work)))
    try:
        pc.until("Try or Install Ubuntu Server", 180)
        pc.press("ret")
        pc.until("Pick a username", 600)
        time.sleep(3)
        for word in ("Jure", "video-server", "jure", PASSWORD, PASSWORD):
            pc.type(word)
            pc.press("tab")
        pc.screen()
        pc.press("ret")
        pc.until("Confirm destructive action", 300)             # nothing was written so far, and No is chosen
        pc.press("down", "ret")
        pc.until("Reboot Now", 2400)                            # "Installation complete!" stands above it, white on orange
        pc.press("down", "ret")                                 # after a question on the way it does not restart by itself
        while pc.until("server login", 600, "remove the installation medium") != "server login":
            pc.tell("device_del stick")
            pc.press("ret")
            time.sleep(20)
        print(pc.screen())
        end = time.monotonic() + 180
        while not (got := ssh("cloud-init status --wait >/dev/null; hostname; id -Gn; lsblk -o NAME,ROTA,SIZE,FSTYPE,PARTLABEL,MOUNTPOINT; command -v tmux git; cat /etc/default/keyboard; timedatectl show -p Timezone")):
            if time.monotonic() > end:
                raise SystemExit("he cannot get in over SSH with the password he typed")
            time.sleep(10)
        print(got)
        assert got.startswith("video-server\n") and "sudo" in got and "crypto_LUKS" not in got and "LVM" not in got
        assert re.search(r"nvme0n1p\d .*ext4.* /\n", got) and "slike" in got, "it did not take the SSD, or it touched the other disk"
        assert "/usr/bin/tmux" in got and "/usr/bin/git" in got and 'XKBLAYOUT="hr"' in got and "Europe/Zagreb" in got
        assert re.search(r"Adresa: *10\.0\.2\.15", pc.screen()), "the login screen does not show the address"
    finally:
        pc.screen()
        pc.proc.kill()
    print("PASS: from the stick to a server he can reach")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
