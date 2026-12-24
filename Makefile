PYTHON ?= python3

.PHONY: prepare integrity notebook submission claims audit tests simulator
prepare:
	$(PYTHON) tools/prepare_evidence.py
integrity: prepare
	$(PYTHON) -B campaign/verify_manifest.py
notebook:
	$(PYTHON) -B campaign/scripts/reproduce_notebook_example.py
submission: prepare
	$(PYTHON) -B aina_analysis/reproduce_submission.py --out outputs/submission
claims: prepare
	$(PYTHON) -B aina_analysis/verify_claims.py --out outputs/claims
audit: prepare
	$(PYTHON) -B campaign/scripts/reproduce_analysis.py --out outputs/full_audit
tests:
	$(PYTHON) -B -m unittest discover -s tests -v
	$(PYTHON) -B -m unittest discover -s campaign/source -p test_validation.py -v
simulator:
	$(PYTHON) tools/prepare_simulator.py
