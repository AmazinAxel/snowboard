{
  description = "Snowboard: KiCad + CAD tooling";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      # Native libs for pip wheels (OCP/cadquery/build123d, vtk).
      libs = with pkgs; [ stdenv.cc.cc.lib zlib libGL libglvnd xorg.libX11 xorg.libXrender expat fontconfig freetype ];
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          kicad uv f3d
          python312
        ];
        LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath libs;
        UV_PYTHON_DOWNLOADS = "never";
        shellHook = ''
          unset PYTHONPATH
          export SNOW_VENV="$HOME/.cache/snowlayer-venv"
          [ -d "$SNOW_VENV" ] || uv venv -p ${pkgs.python312}/bin/python "$SNOW_VENV"
          export VIRTUAL_ENV="$SNOW_VENV" PATH="$SNOW_VENV/bin:$PATH"
        '';
      };
    };
}
