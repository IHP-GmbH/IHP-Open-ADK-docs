# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
export ADK_TOOLS_IMAGE="$(docker image inspect --format '{{.Id}}' adk-tools:dev)"
