.DEFAULT_GOAL := all

PROJECT_ROOT := $(abspath ../..)
REPO_ROOT := $(PROJECT_ROOT)/.course/ecsw-assignments-public
TARGET = chacha20_extended
SRC_DIR = .
BUILD_DIR = $(PROJECT_ROOT)/.build/extended
PLATFORM ?= qemu
OBJS = $(BUILD_DIR)/main.o $(BUILD_DIR)/chacha20.o
CFLAGS += -I$(REPO_ROOT)/assignment1-chacha20/src

include $(REPO_ROOT)/common/Makefile.common

$(BUILD_DIR)/main.o: main.c $(REPO_ROOT)/assignment1-chacha20/src/chacha20_wrapper.h
	@mkdir -p $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/chacha20.s: $(PROJECT_ROOT)/src/chacha20.jazz
	@mkdir -p $(BUILD_DIR)
	$(JASMINC) $(JASMINFLAGS) -o $@ $<
	@sha256sum $< > $(BUILD_DIR)/source.sha256

$(BUILD_DIR)/chacha20.o: $(BUILD_DIR)/chacha20.s
	$(AS) $(ARCH_FLAGS) $< -o $@
