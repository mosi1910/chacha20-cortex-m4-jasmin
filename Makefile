.DEFAULT_GOAL := help
.NOTPARALLEL:

PYTHON ?= python3
JASMINC ?= jasminc
JASMINCT ?= jasmin-ct
PLATFORM ?= stm32f4discovery
SERIAL_PORT ?= /dev/ttyUSB0
COURSE_DIR := .course/ecsw-assignments-public
ASSIGNMENT := $(COURSE_DIR)/assignment1-chacha20

.PHONY: help setup prepare-validation prepare-benchmark compile check-ct \
        test-reference test-qemu check-safety test-board bench-board

help:
	@echo "make setup          Fetch the pinned course harness and install the source"
	@echo "make compile        Compile src/chacha20.jazz into .build/chacha20.s"
	@echo "make check-ct       Run plain jasmin-ct"
	@echo "make test-reference Check the upstream Python reference model"
	@echo "make test-qemu      Run compiled implementation tests in QEMU"
	@echo "make check-safety   Run supplied safety checks (lengths 1-256)"
	@echo "make test-board     Build, flash, and test the physical board"
	@echo "make bench-board    Build, flash, and benchmark through 1024 bytes"
	@echo "make prepare-board  Prepare board dependencies without flashing"
	@echo "make benchmark-analysis  Regenerate the recorded ten-batch statistics"
	@echo "make test-benchmark-analysis  Test benchmark parsing and failure cases"

setup prepare-validation:
	@$(PYTHON) tools/prepare_course.py --mode validation

prepare-benchmark:
	@$(PYTHON) tools/prepare_course.py --mode benchmark

compile:
	@mkdir -p .build
	@$(JASMINC) -arch arm-m4 -system linux -o .build/chacha20.s src/chacha20.jazz

check-ct:
	@$(JASMINCT) --arch=arm-m4 src/chacha20.jazz

test-reference: prepare-validation
	@$(MAKE) -C $(ASSIGNMENT) test-reference

test-qemu: prepare-validation
	@$(MAKE) -C $(ASSIGNMENT) JASMINC="$(JASMINC)" test-qemu

check-safety: prepare-validation
	@$(MAKE) -C $(ASSIGNMENT) JASMINC="$(JASMINC)" check-safety

test-board: prepare-validation
	@$(MAKE) board-library
	@$(MAKE) -C $(ASSIGNMENT) JASMINC="$(JASMINC)" PLATFORM="$(PLATFORM)" SERIAL_PORT="$(SERIAL_PORT)" test-board

bench-board: prepare-benchmark
	@$(MAKE) board-library
	@$(MAKE) -C $(ASSIGNMENT) JASMINC="$(JASMINC)" PLATFORM="$(PLATFORM)" SERIAL_PORT="$(SERIAL_PORT)" bench-board

# BEGIN Step 4 extended correctness
.PHONY: test-extended-reference test-extended-qemu

test-extended-reference:
	@$(PYTHON) tests/test_extended.py --check-reference-only

test-extended-qemu: prepare-validation
	@$(PYTHON) tests/test_extended.py --check-reference-only
	@$(MAKE) -C tests/firmware PLATFORM=qemu JASMINC="$(JASMINC)" all
	@$(PYTHON) tests/test_extended.py --report .logs/extended/report.json
# END Step 4 extended correctness

# BEGIN Step 5 extended safety
.PHONY: check-safety-extended

check-safety-extended:
	@$(PYTHON) tools/check_safety_extended.py --jasminc "$(JASMINC)"
# END Step 5 extended safety

# BEGIN Step 7 hardware preparation and benchmark analysis
.PHONY: prepare-board board-library benchmark-analysis test-benchmark-analysis

# Build generated family headers before the firmware compiles main.c.
prepare-board: prepare-validation
	@$(MAKE) board-library

board-library:
	@case "$(PLATFORM)" in \
	  stm32f4discovery) board_family=stm32/f4 ;; \
	  board) board_family=stm32/l4 ;; \
	  *) echo "Unsupported board platform: $(PLATFORM)" >&2; exit 2 ;; \
	esac; \
	test -d "$(COURSE_DIR)/common/libopencm3" || { echo "Run make setup first" >&2; exit 2; }; \
	$(MAKE) -C "$(COURSE_DIR)/common/libopencm3" TARGETS="$$board_family"

benchmark-analysis:
	@$(PYTHON) tools/analyze_benchmarks.py

test-benchmark-analysis:
	@$(PYTHON) -m unittest discover -s tools/tests -p test_benchmark_analysis.py
# END Step 7 hardware preparation and benchmark analysis

# CI routing tests use only host Python and Git.
.PHONY: test-ci-routing
test-ci-routing:
	@$(PYTHON) -m unittest discover -s tools/tests -p test_ci_paths.py
