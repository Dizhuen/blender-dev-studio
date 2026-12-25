.PHONY: setup check test new-asset build inspect clean

ASSET ?= hard_surface_prop
SLUG ?= my_asset
TEMPLATE ?= hard_surface_prop

setup:
	bash tools/setup_blender.sh

check:
	python3 tools/check_project.py

test:
	python3 tools/run_blender.py tests/run_blender_tests.py

new-asset:
	@if [ -d "assets/$(SLUG)" ]; then echo "ERROR: assets/$(SLUG) already exists"; exit 1; fi
	@if [ ! -d "templates/$(TEMPLATE)" ]; then echo "ERROR: unknown template '$(TEMPLATE)'"; exit 1; fi
	cp -r "templates/$(TEMPLATE)" "assets/$(SLUG)"
	@echo "Created assets/$(SLUG) from templates/$(TEMPLATE)"

build:
	@if [ -f "assets/$(ASSET)/build.py" ]; then \
		python3 tools/run_blender.py "assets/$(ASSET)/build.py" -- --out "assets/$(ASSET)/out"; \
	elif [ -f "templates/$(ASSET)/build.py" ]; then \
		python3 tools/run_blender.py "templates/$(ASSET)/build.py" -- --out "templates/$(ASSET)/out"; \
	else \
		echo "ERROR: build.py not found for ASSET=$(ASSET)"; exit 1; \
	fi

inspect:
	@if [ -f "assets/$(ASSET)/out/asset.blend" ]; then \
		python3 tools/run_blender.py tools/render_inspect.py --blend "assets/$(ASSET)/out/asset.blend" -- --out "assets/$(ASSET)/out" --spec "assets/$(ASSET)/spec.json" --asset "$(ASSET)"; \
	elif [ -f "templates/$(ASSET)/out/asset.blend" ]; then \
		python3 tools/run_blender.py tools/render_inspect.py --blend "templates/$(ASSET)/out/asset.blend" -- --out "templates/$(ASSET)/out" --spec "templates/$(ASSET)/spec.json" --asset "$(ASSET)"; \
	else \
		echo "ERROR: asset.blend not found for ASSET=$(ASSET). Run 'make build ASSET=$(ASSET)' first."; exit 1; \
	fi

clean:
	rm -rf templates/*/out assets/*/out __pycache__ blender_kit/__pycache__ tools/__pycache__ tests/__pycache__
