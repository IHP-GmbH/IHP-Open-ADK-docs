# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
#
# Minimal makefile for Sphinx documentation.

SPHINXOPTS    ?= -j auto -W --keep-going
SPHINXBUILD   ?= sphinx-build
SOURCEDIR     = .
BUILDDIR      = _build
PYTHON        ?= python3

.PHONY: docs setup preprocess check-blocks build linkcheck latexpdf clean display help

# Default: full local build chain.
docs: clean setup preprocess build display

setup:
	$(PYTHON) -m pip install -r requirements.txt

# Regenerate every table and CLI transcript from the pinned sources under src/.
# Mirrors the pre_build jobs in ../.readthedocs.yaml; keep the two in sync.
preprocess:
	$(PYTHON) scripts/gen_rule_tables.py
	$(PYTHON) scripts/gen_adapter_table.py
	$(PYTHON) scripts/gen_connection_methods.py
	$(PYTHON) scripts/gen_version_matrix.py
	$(PYTHON) scripts/gen_cli_usage.py
	$(PYTHON) scripts/gen_build_recipe.py
	$(PYTHON) scripts/gen_interposer_stack.py
	$(PYTHON) scripts/gen_frame_values.py
	$(PYTHON) scripts/gen_admission_values.py
	$(PYTHON) scripts/check_validation_rules.py
	$(PYTHON) scripts/check_bump_mirror.py
	$(PYTHON) scripts/check_exit_codes.py
	$(PYTHON) scripts/check_review_texts.py
	$(PYTHON) scripts/gen_example_blocks.py
	$(PYTHON) scripts/gen_export_refusals.py
	$(PYTHON) scripts/gen_shared_data.py
	$(PYTHON) scripts/gen_state_help.py
	$(PYTHON) scripts/gen_mixed_simulation.py

# Local only: the from-scratch guide's include files against the adk-examples commit they
# name. Needs ADK_DOCS_EXAMPLES_ROOT, a checkout holding that commit; the public build has none.
check-blocks:
	$(PYTHON) scripts/gen_example_blocks.py --check

build:
	$(SPHINXBUILD) -b html $(SPHINXOPTS) $(SOURCEDIR) $(BUILDDIR)/html

linkcheck:
	$(SPHINXBUILD) -b linkcheck $(SOURCEDIR) $(BUILDDIR)/linkcheck

latexpdf:
	$(SPHINXBUILD) -b latex $(SOURCEDIR) $(BUILDDIR)/latex
	$(MAKE) -C $(BUILDDIR)/latex all-pdf

clean:
	rm -rf $(BUILDDIR)

display:
	xdg-open $(BUILDDIR)/html/index.html >/dev/null 2>&1 || true

help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS)
