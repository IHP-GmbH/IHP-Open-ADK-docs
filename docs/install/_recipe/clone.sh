# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
# the clone lives at ADK_TOOLS_ROOT, outside ADK_WORK; the
# die-views/ folder of the adk-examples checkout at ADK_EXAMPLES_ROOT has to
# match die-views.sha256
export ADK_TOOLS_ROOT=~/adk-tools ADK_EXAMPLES_ROOT=~/adk-examples
export STAGE_DIE_VIEWS_DIR="$ADK_EXAMPLES_ROOT/die-views"
# optional: a second tree of examples whose die contracts the records must be
# bound to; the stager runs the die views check on it, --check included
export STAGE_DIE_VIEWS_SHIPPED="$ADK_EXAMPLES_ROOT"
git clone --branch v2026.12.1 --recurse-submodules https://github.com/IHP-GmbH/ADK-Tools.git \
    "$ADK_TOOLS_ROOT"
cd "$ADK_TOOLS_ROOT"
./stage-sources.sh --check && ./stage-die-views.sh --check
