from configparser import ConfigParser
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from releng import env, env_ohos
from releng.machine_spec import MachineSpec


class OhosEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory(prefix="ohos SDK ")
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.native = self.root / "native"
        paths = ["sysroot/usr/include/stdio.h", "sysroot/usr/lib/aarch64-linux-ohos/libc.so"]
        paths += ["llvm/bin/" + name for _, name in env_ohos.SDK_BINARIES]
        for name in paths:
            path = self.native / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def generate(self, machine=None, environ=None):
        return env.generate_machine_config(
            machine or MachineSpec.parse("ohos-arm64"),
            MachineSpec("linux", "x86_64"), True,
            environ if environ is not None else {"OHOS_NATIVE_HOME": str(self.native)},
            None, None, None, "static", self.root / "build")

    def test_triplets_select_ohos_instead_of_linux(self):
        for raw in ["ohos-arm64", "aarch64-linux-ohos", "aarch64-unknown-linux-ohos"]:
            machine = MachineSpec.parse(raw)
            self.assertEqual(machine.identifier, "ohos-arm64")
            self.assertEqual(machine.system, "linux")
            self.assertEqual(machine.subsystem, "ohos")
            self.assertEqual(machine.cpu_family, "aarch64")
        self.assertEqual(MachineSpec.parse("aarch64-linux-musl").identifier, "linux-arm64-musl")
        self.assertEqual(MachineSpec.parse("aarch64-linux-gnu").identifier, "linux-arm64")

    def test_cross_file_preserves_sdk_paths_with_spaces_and_flags(self):
        generated = self.generate(environ={
            "OHOS_NATIVE_HOME": str(self.native),
            "CPPFLAGS": "-DCPP_SENTINEL=1",
            "CFLAGS": "-DC_SENTINEL=1",
            "CXXFLAGS": "-DCXX_SENTINEL=1",
            "LDFLAGS": "-Wl,--build-id",
        })
        config = ConfigParser(interpolation=None)
        config.read(generated.machine_file)
        constants = {key: eval(value) for key, value in config["constants"].items()}
        cc = eval(config["binaries"]["c"], {}, constants)
        self.assertEqual(cc[0], str(self.native / "llvm/bin/clang"))
        self.assertIn("--target=aarch64-linux-ohos", cc)
        self.assertIn(f"--sysroot={self.native / 'sysroot'}", cc)
        options = config["built-in options"]
        c_args = eval(options["c_args"], {}, constants)
        cpp_args = eval(options["cpp_args"], {}, constants)
        self.assertIn("-D__MUSL__", c_args)
        self.assertIn("-DCPP_SENTINEL=1", c_args)
        self.assertIn("-DC_SENTINEL=1", c_args)
        self.assertNotIn("-DC_SENTINEL=1", cpp_args)
        self.assertIn("-DCXX_SENTINEL=1", cpp_args)
        self.assertIn("-Wl,--build-id", eval(options["c_link_args"], {}, constants))
        self.assertEqual(config["properties"]["needs_exe_wrapper"], "true")
        self.assertEqual(config["host_machine"]["subsystem"], "'ohos'")

    def test_sdk_is_required_and_must_be_complete(self):
        for environ in [{}, {"OHOS_NATIVE_HOME": "relative/native"}]:
            with self.assertRaises(env_ohos.SdkNotFoundError):
                self.generate(environ=environ)
        (self.native / "llvm/bin/llvm-ar").unlink()
        with self.assertRaisesRegex(env_ohos.SdkNotFoundError, "llvm-ar"):
            self.generate()

    def test_unverified_targets_are_rejected(self):
        for raw in ["ohos-x86_64", "ohos-arm", "ohos-arm64-musl"]:
            with self.assertRaisesRegex(ValueError, "limited to ARM64"):
                self.generate(MachineSpec.parse(raw))


if __name__ == "__main__":
    unittest.main()
