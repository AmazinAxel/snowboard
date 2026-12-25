{
  description = "Snowboard: KiCad + CAD tooling";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      # kikit -> pybars3 flagged insecure (template lib, local-only use).
      pkgs = import nixpkgs { inherit system; config.permittedInsecurePackages = [ "python3.14-pybars3-0.9.7" ]; };
      # Native libs for pip wheels (OCP/cadquery/build123d, vtk).
      libs = with pkgs; [ stdenv.cc.cc.lib zlib libGL libglvnd xorg.libX11 xorg.libXrender expat fontconfig freetype ];
      # KiCad's pcbnew SWIG module is built for KiCad's own python (3.14), not the CAD venv (3.12).
      kpy = pkgs.python314;
      pcbnewPath = "${pkgs.kicad.base}/lib/python3.14/site-packages";
      # `kpy script.py`: EDA python (pcbnew + kipy + kicad-skip), separate venv.
      kpyBin = pkgs.writeShellScriptBin "kpy" ''
        export PYTHONPATH="${pcbnewPath}"
        exec "$SNOW_EDA_VENV/bin/python" "$@"
      '';
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          kicad uv f3d
          python312 kpy kpyBin
          freerouting kikit interactive-html-bom
          bubblewrap           # .mcp.json: freerouting's unauthenticated HTTP API in a network of its own
          imagemagick librsvg poppler-utils   # librsvg: fab.sh mockup.png
          wchisp wlink bluez   # flash/debug; btmon for BLE interval checks
          openems              # optional antenna sanity sim
        ];
        LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath libs;
        UV_PYTHON_DOWNLOADS = "never";
        shellHook = ''
          unset PYTHONPATH
          export SNOW_VENV="$HOME/.cache/snowlayer-venv"
          export SNOW_EDA_VENV="$HOME/.cache/snowlayer-eda-venv"
          [ -d "$SNOW_VENV" ] || uv venv -p ${pkgs.python312}/bin/python "$SNOW_VENV"
          [ -d "$SNOW_EDA_VENV" ] || uv venv -p ${kpy}/bin/python "$SNOW_EDA_VENV"
          export VIRTUAL_ENV="$SNOW_VENV" PATH="$SNOW_VENV/bin:$PATH"
        '';
      };
    };
}
