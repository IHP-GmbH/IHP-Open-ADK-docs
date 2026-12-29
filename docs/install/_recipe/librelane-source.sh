curl -L https://github.com/librelane/librelane/archive/359bedc8aef928648b2fa247b9e845f4ec934276.tar.gz | tar xz
mv librelane-359bedc8aef928648b2fa247b9e845f4ec934276 source
rmdir source/test/designs source/test/steps/all
nix-store --add source
