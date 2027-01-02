# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
nix build .#openroad .#librelane .#librelane-python .#sg13g2-pdk .#sg13cmos5l-pdk \
    .#cosim-devshell .#mixsim-ngspice .#mixsim-iverilog .#sg13g2-osdi \
    .#gtkwave .#gaw .#xschem .#vams-devshell
