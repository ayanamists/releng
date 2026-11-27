# releng

Build system infrastructure to ensure fast and consistent builds across projects.

Intended to be used as a git submodule at `/releng` in projects.

## Setting up a new project

1. Set up the repo:

  ```sh
$ git init my-project
$ cd my-project
$ git submodule add https://github.com/frida/releng.git
$ cp releng/meson-scripts/* .
$ echo -e '/build/\n/deps/' > .gitignore
  ```

2. Create `meson.build` containing:

  ```meson
project('my-project', 'vala', version: '1.0.0')
executable('hello', 'hello.vala', dependencies: dependency('glib-2.0'))
  ```

3. Create `hello.vala` containing:

  ```vala
int main (string[] args) {
	print ("Hello World from Vala!\n");
	return 0;
}
  ```

4. Build and run:

  ```sh
$ make
$ ./build/hello
Hello World from Vala!
$
  ```

## Cross-compiling

### iOS

  ```sh
$ ./configure --host=ios-arm64
$ make
  ```

### Android

  ```sh
$ ./configure --host=android-arm64
$ make
  ```

### HarmonyOS / OpenHarmony (ARM64)

Point `OHOS_NATIVE_HOME` at the Native SDK directory containing `llvm/` and
`sysroot/`, then configure with `--host=ohos-arm64`. The compiler triplets
`aarch64-linux-ohos` and `aarch64-unknown-linux-ohos` select the same target.
The initial target supports ARM64 only.

```sh
$ export OHOS_NATIVE_HOME=/path/to/sdk/native
$ ./configure --host=ohos-arm64 --without-prebuilds=sdk:host
$ make
```

This selects the SDK's Clang and OHOS sysroot, preserving the `ohos` subsystem
while reusing Linux-compatible userspace backends. The Meson `linux` system and
kernel fields describe that compatibility choice; they do not identify the
device's actual kernel. Cross-compilation does not establish runtime API or
executable-memory support. Host dependencies must be built from source until
an OHOS SDK bundle is available.

### Raspberry Pi

  ```sh
$ sudo apt-get install g++-arm-linux-gnueabihf
$ ./configure --host=arm-linux-gnueabihf
$ make
  ```

### Apple OSes from Linux

Install [Limbo](https://github.com/oleavr/limbo) with its binfmt
handlers and a sysroot containing Xcode, then point releng at the sysroot:

  ```sh
$ export LIMBO_SYSROOT=$HOME/macos
$ ./configure --host=macos-arm64e
$ make
  ```
