{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
    in
    {
      devShells.${system}.default = (pkgs.buildFHSEnv {
        name = "snowlayer-conifer";

        targetPkgs = p: with p; [
          platformio-core

          # Manual recovery tool only. PlatformIO uploads use its own packages
          # (tool-openocd-riscv-wch for wch-link, tool-wchisp for isp), put on
          # PATH by pio; nixpkgs' mainline openocd lacks WCH RISC-V support, and
          # platformio-core brings its own Python.
          wchisp # factory-bootloader flasher

          # Shared libs the PlatformIO-bundled binaries expect. These are
          # prebuilt FHS ELFs (pio ships its own openocd), so they dynamically link
          # against the usual suspects.
          stdenv.cc.cc.lib
          zlib
          libusb1
          ncurses5
          systemd # libudev.so.1, needed by the bundled openocd
        ];

        profile = ''
          export PLATFORMIO_CORE_DIR="$PWD/.platformio"
        '';
      }).env;
    };
}
