# Helper functions for the labgrid-boardkit test suites and strategies

import re

default_bootargs = (
    "console=tty1 "
    "console=ttyS0,115200 "
    "consoleblank=0 "
    "earlycon=sbi "
    "fsck.fix=yes "
    "fsck.repair=yes "
    "loglevel=7 "
    "net.ifnames=0 "
    "no_console_suspend "
    "plymouth.ignore-serial-consoles "
    "rootwait "
    "rw "
    "splash "
    "systemd.journald.storage=volatile "
)

default_serverip = "192.168.40.166"


def kernel_version_in(version: str, uname: str) -> bool:
    """True if the kernel recipe's version (as CI takes it from the deployed
    kernel's file name, e.g. "7.4-rc1") is the one ``uname`` reports. The
    kernel always has a sublevel, so an rc reports "7.4.0-rc1"."""
    return version in uname or re.sub(r"^(\d+\.\d+)(?=-|$)", r"\1.0", version) in uname


def check_cpuinfo(shell):
    """Every CPU the kernel knows about is listed in /proc/cpuinfo, which only
    has the online ones: a CPU that failed to come up is missing."""
    cpuinfo = shell.run_check("cat /proc/cpuinfo", timeout=60.0)
    listed = {
        f"cpu{value.strip()}"
        for key, _, value in (line.partition(":") for line in cpuinfo)
        if key.strip() == "processor"
    }
    expected = set(shell.run_check("(cd /sys/devices/system/cpu && printf '%s\\n' cpu[0-9]*)"))
    assert listed == expected, "\n".join(cpuinfo)


def uboot_stage(strategy):
    if strategy.staged:
        return
    strategy.target.activate(strategy.tftp)

    for name, image in strategy.target.env.config.get_images().items():
        if name.startswith("tftp-"):
            strategy.tftp.stage(image)

    strategy.target.deactivate(strategy.tftp)
    strategy.staged = True


def uboot_set_server_ip(strategy, serverip=default_serverip):
    strategy.uboot.run("setenv autoload no")
    # uboot.ethaddr: for a U-Boot that can't read the board's MAC and makes
    # up a random one, which a DHCP server serving only known MACs ignores.
    if ethaddr := strategy.manifest.get("uboot", {}).get("ethaddr"):
        strategy.uboot.run_check(f"setenv ethaddr {ethaddr}")
    # run_check: a failed dhcp/tftpboot should fail here, not as a confusing
    # boot timeout later.
    # uboot.dhcp_timeout covers PHY autonegotiation too, which dhcp waits for.
    timeout = strategy.manifest.get("uboot", {}).get("dhcp_timeout", 10)
    strategy.uboot.run_check("dhcp", timeout=timeout)
    strategy.uboot.run(f"setenv serverip {serverip}")


def uboot_set_bootargs(strategy, bootargs=default_bootargs):
    strategy.uboot.run(f"setenv bootargs {bootargs}")


def uboot_tftpboot_file(strategy, loadaddr, board_name, file_name):
    strategy.uboot.run_check(f"tftpboot {loadaddr} {board_name}/{file_name}")
