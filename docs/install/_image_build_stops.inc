The image cannot be built from scratch at present, |release-tag| included. One
file that ``nix build`` downloads, a build of the OpenVAF-Reloaded compiler, is
no longer on its server, and the build stops there unless your Nix store already
holds that file. The next release is to mend this. An image you built earlier
still runs. Without the image, :doc:`/install/02_host` installs the board, export,
rule check and viewing tools on your own machine.
