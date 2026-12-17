import pytest

from labgrid_boardkit.helpers import check_cpuinfo, kernel_version_in

UNAME_RC = "Linux (none) 7.4.0-rc1-00004-g55b82fc69e99 #1 SMP PREEMPT_DYNAMIC riscv64 GNU/Linux"


def test_kernel_version_in():
    assert kernel_version_in("7.4-rc1", UNAME_RC)
    assert kernel_version_in("7.4", "Linux k3 7.4.0 #1 SMP")
    assert kernel_version_in("6.18.3", "Linux k3 6.18.3-k3 #1 SMP")
    assert not kernel_version_in("7.4-rc2", UNAME_RC)
    assert not kernel_version_in("7.3", UNAME_RC)


class FakeShell:
    def __init__(self, cpuinfo, cpus):
        self.cpuinfo, self.cpus = cpuinfo, cpus

    def run_check(self, cmd, timeout=None):
        return self.cpuinfo if "/proc/cpuinfo" in cmd else self.cpus


def test_check_cpuinfo():
    cpuinfo = ["processor\t: 0", "hart\t\t: 1", "isa\t\t: rv64imafdc", "", "processor\t: 1"]
    check_cpuinfo(FakeShell(cpuinfo, ["cpu0", "cpu1"]))
    with pytest.raises(AssertionError):
        check_cpuinfo(FakeShell(cpuinfo, ["cpu0", "cpu1", "cpu2"]))
    with pytest.raises(AssertionError):
        check_cpuinfo(FakeShell([], ["cpu0"]))
