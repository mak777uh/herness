PYTHON ?= python
export PYTHONPATH := src

.PHONY: check test validate registry selftest sources-offline sources audit library provenance coverage cells docs claims readiness interop locks rust parity parity-precedence signing sandbox fuzz-canonical clean

check: selftest test validate registry sources-offline audit library provenance cells docs claims
	@echo "all gates green"

test:
	$(PYTHON) -m unittest discover -s tests -v

validate:
	$(PYTHON) -m nomos validate

registry:
	$(PYTHON) -m nomos registry build --check

selftest:
	$(PYTHON) -m nomos selftest

sources-offline:
	$(PYTHON) -m nomos sources verify --offline

sources:
	$(PYTHON) -m nomos sources verify

audit:
	$(PYTHON) -m nomos audit

library:
	$(PYTHON) -m nomos library check

provenance:
	$(PYTHON) -m nomos provenance --check

cells:
	$(PYTHON) -m nomos cells --core --json > /dev/null

docs:
	$(PYTHON) -m nomos docs check

demo:
	$(PYTHON) -m nomos check stacks/uk-dp-core.stack.json --json

clean:
	rm -rf .cache build dist *.egg-info src/*.egg-info
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
rust:
	cargo test --manifest-path core/Cargo.toml

parity:
	cargo build --release --manifest-path core/Cargo.toml
	$(PYTHON) tools/parity.py --bin core/target/release/nomos-core
fuzz-canonical:
	cargo build --release --manifest-path core/Cargo.toml
	$(PYTHON) tools/fuzz_canonical.py --bin core/target/release/nomos-core --iterations 150
parity-precedence:
	cargo build --release --manifest-path core/Cargo.toml
	$(PYTHON) tools/precedence_parity.py --bin core/target/release/nomos-core
signing:
	cargo build --release --manifest-path core/Cargo.toml
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -p "test_signing.py"
sandbox:
	cargo build --release --manifest-path core/Cargo.toml
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -p "test_sandbox.py"

coverage:
	$(PYTHON) -m nomos coverage --all

claims:
	$(PYTHON) -m nomos claims-lint

readiness:
	$(PYTHON) -m nomos readiness

interop:
	$(PYTHON) -m nomos interop

locks:
	$(PYTHON) -m nomos check stacks/uk-dp-core.stack.json --lock-check stacks/uk-dp-core.lock.json
	$(PYTHON) -m nomos check stacks/planetary-demo.stack.json --lock-check stacks/planetary-demo.lock.json
