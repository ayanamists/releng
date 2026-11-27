from configparser import ConfigParser
from pathlib import Path
import shlex
from typing import Callable, Dict, List, Optional

from .machine_file import strv_to_meson
from .machine_spec import MachineSpec


def init_machine_config(machine: MachineSpec,
                        build_machine: MachineSpec,
                        is_cross_build: bool,
                        environ: Dict[str, str],
                        toolchain_prefix: Optional[Path],
                        sdk_prefix: Optional[Path],
                        call_selected_meson: Callable,
                        config: ConfigParser,
                        outpath: List[str],
                        outenv: Dict[str, str],
                        outdir: Path,
                        apple_min_os: Optional[Dict[str, str]] = None):
    if machine.arch != "arm64" or machine.config is not None:
        raise ValueError("OHOS support is currently limited to ARM64 without a configuration suffix")

    raw_native_home = environ.get("OHOS_NATIVE_HOME")
    native_home = Path(raw_native_home) if raw_native_home else None
    if native_home is None or not native_home.is_absolute():
        raise SdkNotFoundError("OHOS_NATIVE_HOME must point to the absolute path of the Native SDK")

    llvm_bindir = native_home / "llvm" / "bin"
    sysroot = native_home / "sysroot"
    for path in [llvm_bindir / ("clang" + build_machine.executable_suffix),
                 sysroot / "usr" / "include" / "stdio.h",
                 sysroot / "usr" / "lib" / "aarch64-linux-ohos" / "libc.so"]:
        if not path.is_file():
            raise SdkNotFoundError(f"Incomplete OHOS Native SDK: missing {path}")

    binaries = config["binaries"]
    for identifier, tool_name in SDK_BINARIES:
        path = llvm_bindir / (tool_name + build_machine.executable_suffix)
        if not path.is_file():
            raise SdkNotFoundError(f"Incomplete OHOS Native SDK: missing {path}")
        value = strv_to_meson([str(path)])
        if identifier in {"c", "cpp"}:
            value += " + common_flags"
        binaries[identifier] = value

    read_envflags = lambda name: shlex.split(environ.get(name, ""))
    constants = config["constants"]
    constants["common_flags"] = strv_to_meson([
        "--target=aarch64-linux-ohos",
        f"--sysroot={sysroot}",
    ])
    constants["c_like_flags"] = strv_to_meson([
        "-D__MUSL__",
        "-ffunction-sections",
        "-fdata-sections",
        "-funwind-tables",
        "-fstack-protector-strong",
    ] + read_envflags("CPPFLAGS"))
    constants["linker_flags"] = strv_to_meson([
        "--rtlib=compiler-rt",
        "-Wl,-z,relro",
        "-Wl,-z,now",
        "-Wl,-z,noexecstack",
        "-Wl,--gc-sections",
    ] + read_envflags("LDFLAGS"))

    options = config["built-in options"]
    options["c_args"] = "c_like_flags + " + strv_to_meson(read_envflags("CFLAGS"))
    options["cpp_args"] = "c_like_flags + " + strv_to_meson(read_envflags("CXXFLAGS"))
    options["c_link_args"] = "linker_flags"
    options["cpp_link_args"] = "linker_flags + ['-static-libstdc++']"
    options["b_lundef"] = "true"


class SdkNotFoundError(Exception):
    pass


SDK_BINARIES = [
    ("c", "clang"),
    ("cpp", "clang++"),
    ("ar", "llvm-ar"),
    ("nm", "llvm-nm"),
    ("ranlib", "llvm-ranlib"),
    ("strip", "llvm-strip"),
    ("readelf", "llvm-readelf"),
    ("objcopy", "llvm-objcopy"),
    ("objdump", "llvm-objdump"),
]
