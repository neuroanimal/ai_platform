req:
	cd config/requirements && \
	pip install pip-tools && \
	pip-compile base.in

	cd config/requirements && \
	pip-compile pandas.in && \
	pip-compile dask.in && \
	pip-compile pyspark.in && \
	pip-compile test.in

	cd config/requirements && \
	pip-compile r.in && \
	pip-compile julia.in

	pip install -r config/requirements/base.txt && \
	pip install -r config/requirements/dask.txt && \
	pip install -r config/requirements/test.txt

	pip install -r config/requirements/r.txt
	pip install -r config/requirements/julia.txt

.PHONY: lint-ruff typecheck-ty typecheck-pyrefly install install-all install-llm install-ml install-rag install-viz install-speech install-dev install-js test test-all-venvs clean system-deps

# Static checks of ai_algorithms only (findings are reported, not fixed, 2026-12-13:
# ruff 21, ty 33, pyrefly 1). VENV is the venv that has the tools installed.
VENV ?= $(HOME)/repo/.venv.ai313
AIA_DIR = code/backend/service_layer/ai_algorithms/

lint-ruff:
	$(VENV)/bin/ruff check --no-cache $(AIA_DIR)

typecheck-ty:
	$(VENV)/bin/ty check --python $(VENV) $(AIA_DIR)

typecheck-pyrefly:
	$(VENV)/bin/pyrefly check --python-interpreter-path $(VENV)/bin/python $(AIA_DIR)

# Install system dependencies (Linux/WSL only)
system-deps:
	sudo apt-get update
	sudo apt-get install -y libjpeg-dev zlib1g-dev libtiff-dev libfreetype6-dev liblcms2-dev libwebp-dev gfortran libgfortran5

# Install JavaScript dependencies
install-js:
	cd config/requirements && yarn install

# Install core only
install:
	pip install -e .

# Install everything (includes PyTorch/TensorFlow)
install-all: system-deps install-js
	export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 && pip install --prefer-binary -e ".[all]"
	pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
	pip install tensorflow jax[cpu] mxnet

# Install LLM components
install-llm: system-deps
	export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 && pip install --prefer-binary -e ".[llm]"

# Install ML components (includes PyTorch/TensorFlow)
install-ml: system-deps
	export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 && pip install --prefer-binary -e ".[ml]"
	pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
	pip install tensorflow jax[cpu] mxnet

# Install RAG components
install-rag: system-deps
	export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 && pip install -e ".[rag,vectordb]"

# Install visualization components
install-viz: system-deps
	export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 && pip install --prefer-binary -e ".[viz]"

# Speech extra is empty on purpose (stdlib baseline). Optional stacks are pip-installed by name.
install-speech:
	pip install -e ".[speech]"

# Install development dependencies
install-dev: system-deps
	export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 && pip install --prefer-binary -e ".[all]"
	pip install pytest pytest-cov ruff black isort

# Run tests
test:
	pytest test/

# Run each venv's own tests with its python (see doc/VENVS.md)
test-all-venvs:
	scripts/test_all_venvs.sh

# Clean build artifacts
clean:
	rm -rf build/ dist/ *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
