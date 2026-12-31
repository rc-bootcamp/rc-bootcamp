# Project settings
PROJECT_NAME := rc-bootcamp
SRC_NAME := src
BUILD_NAME := build
PRODUCT_NAME := product

# Supported languages (see https://en.wikipedia.org/wiki/List_of_ISO_639_language_codes)
LANGUAGES := en ja zh

# Supported modes (ex: exercise mode, sol: solution mode)
MODES := ex sol

# Excluded files and folders
EXCLUDED_EXTS = .pyc
EXCLUDED_DIRS = .cache result __pycache__

# List of notebook names (without .ipynb) to be converted to readable markdown/PDF files
MARKDOWNIFY := README

# List of extensions for markdownified files (.ipynb -> .md, .pdf, etc.)
MARKDOWNIFY_EXTS := md pdf

# List of files/folders in the project root to be included in the product
ROOT_TO_INCLUDE := .python-version pyproject.toml uv.lock .vscode/extensions.json LICENSE.txt

# Directories and files
PROJECT_DIR := $(realpath .)
BUILD_DIR := $(PROJECT_DIR)/$(BUILD_NAME)
PRODUCT_DIR := $(PROJECT_DIR)/$(PRODUCT_NAME)
DIST_ARCHIVES := $(PROJECT_NAME)_base.zip
SRC_DIR := $(PROJECT_DIR)/$(SRC_NAME)
BUILD_TOOL := $(PROJECT_DIR)/tool/build.py
NOTEBOOK_CHECK := $(PROJECT_DIR)/tool/check_and_fix_notebook.py
DEPLOY_TOOL := $(PROJECT_DIR)/tool/deploy.py
DIST_TOOL := $(PROJECT_DIR)/tool/dist.py
JUPYTER_FILE := $(shell find $(SRC_DIR) -type f -name "*.ipynb" | sort)
LIBRARY_FILE := $(shell find $(SRC_DIR) -type f -name "*.py" | sort)
ROOT_FILE := $(addprefix $(PROJECT_DIR)/,$(ROOT_TO_INCLUDE))

# Continuous Integration settings
ifeq ($(CI), true)
ECHO_PREFIX := "::group::"
ECHO_SUFFIX := "::endgroup::"
endif

# Targets
.DEFAULT_GOAL := deploy

deploy : $(LANGUAGES)

# Prune only after every selected ZIP was built successfully.
dist : $(addsuffix -dist,$(LANGUAGES)) archive
	python "$(DIST_TOOL)" prune -- "$(PRODUCT_DIR)" $(foreach name,$(DIST_ARCHIVES),"$(name)")

mark : $(addsuffix -mark,$(LANGUAGES))

test : $(addsuffix -test,$(LANGUAGES))

test-init :
	@echo "$(ECHO_PREFIX)[test-init] check all .ipynb and .py files"
	python "$(NOTEBOOK_CHECK)" $(JUPYTER_FILE)
	nbqa ruff $(JUPYTER_FILE)
	ruff check $(LIBRARY_FILE)
	@echo "$(ECHO_SUFFIX)"

# Ignore suffixes for built-in rules
.SUFFIXES :
.SECONDEXPANSION :

# Phony targets
.PHONY : archive beautify clear clean force-assets

# Add the phony prerequisite only if an existing notebook's asset snapshot is stale.
# This is read-only, including under make -q and -n, and only runs for requested notebooks.
asset_prerequisite = $(if $(wildcard $(2)/$(notdir $(1))),$(if $(shell python "$(BUILD_TOOL)" "$(1)" --output_dir "$(2)" --lang "$(3)" --check-assets),,force-assets))

archive :
	python "$(DIST_TOOL)" archive "$(PRODUCT_DIR)/$(PROJECT_NAME)_base.zip"

beautify :
	python "$(NOTEBOOK_CHECK)" $(JUPYTER_FILE) --fix
	nbqa ruff $(JUPYTER_FILE) --fix

clear :
	rm -rf $(PRODUCT_DIR)

clean : clear
	rm -rf $(BUILD_DIR)

help :
	@echo "Available make targets:"
	@make -qp | awk -F':' '/^[a-zA-Z0-9][^$$#\/\t=]*:([^=]|$$)/ {split($$1,A,/ /);for(i in A)print A[i]}' | grep -v "^Makefile$$" | sort -u

# Language and mode specific targets
define MACRO_LANG_MODE_TARGET
$(eval LANG_MODE := $(addprefix $(1)_,$(MODES)))
$(eval LANG_MODE_DIST := $(addsuffix -dist,$(LANG_MODE)))
$(eval LANG_MODE_MARK := $(addsuffix -mark,$(LANG_MODE)))
$(eval LANG_MODE_TEST := $(addsuffix -test,$(LANG_MODE)))

$(1) : $(LANG_MODE)

$(1)-dist : $(LANG_MODE_DIST)

$(1)-mark : $(LANG_MODE_MARK)

$(1)-test : $(LANG_MODE_TEST)

endef
$(foreach lang,$(LANGUAGES),$(eval $(call MACRO_LANG_MODE_TARGET,$(lang))))

# Language and mode specific build rules
define MACRO_LANG_MODE_BUILD
$(eval SUBDIR_NAME := $(if $(filter ex,$(2)),$(PROJECT_NAME)_$(1),$(PROJECT_NAME)_$(1)_$(2)))
$(eval PRODUCT_SUBDIR := $(PRODUCT_DIR)/$(SUBDIR_NAME))
$(eval BUILD_SUBDIR := $(BUILD_DIR)/$(SUBDIR_NAME))

$(eval LANG_EXC_JUPYTER := $(foreach name,$($(1)_exclude),-not -wholename "$(SRC_DIR)/$(name).ipynb"))
$(eval LANG_INC_JUPYTER := $(foreach name,$($(1)_include),-wholename "$(SRC_DIR)/$(name).ipynb" -o))
$(eval LANG_JUPYTER_OPT := $(LANG_EXC_JUPYTER) $(if $(findstring wholename,$(LANG_INC_JUPYTER)),-and \( $(LANG_INC_JUPYTER) -false \)))
$(eval LANG_JUPYTER_FILE := $(shell find $(SRC_DIR) -type f -name "*.ipynb" $(LANG_JUPYTER_OPT) | sort))

# Keep shared files and omit only data belonging to notebooks not selected for this language.
$(eval LANG_OMITTED_NOTEBOOKS := $(filter-out $(LANG_JUPYTER_FILE),$(JUPYTER_FILE)))
$(eval LANG_OMITTED_CHAPTERS := $(patsubst $(SRC_DIR)/%.ipynb,%,$(LANG_OMITTED_NOTEBOOKS)))
$(eval EXC_LIBRARY := $(foreach suf,$(EXCLUDED_EXTS),-not -name "*$(suf)") $(foreach dir,$(EXCLUDED_DIRS),-not -path "$(SRC_DIR)*/$(dir)/*"))
$(eval LANG_EXC_DATA := $(foreach name,$(LANG_OMITTED_CHAPTERS),-not -path "$(SRC_DIR)/data/$(name)/*"))
$(eval LANG_LIBRARY_FILE := $(shell find $(SRC_DIR) -type f -not -name "*.ipynb" $(EXC_LIBRARY) $(LANG_EXC_DATA) | sort))

$(eval BUILD_JUPYTER_FILE := $(patsubst $(SRC_DIR)/%,$(BUILD_SUBDIR)/%,$(LANG_JUPYTER_FILE)))
$(eval BUILD_NOTE_DST = $(foreach file, $(BUILD_JUPYTER_FILE), $(if $(filter $(foreach md,$(MARKDOWNIFY),$(md).ipynb), $(notdir $(file))), , $(file))))
$(eval BUILD_MARK_SRC = $(foreach file, $(BUILD_JUPYTER_FILE), $(if $(filter $(foreach md,$(MARKDOWNIFY),$(md).ipynb), $(notdir $(file))), $(file), )))
$(eval BUILD_MARK_DST := $(foreach ext,$(MARKDOWNIFY_EXTS),$(patsubst %.ipynb,%.$(ext),$(BUILD_MARK_SRC))))
$(eval BUILD_FILE := $(BUILD_NOTE_DST) $(BUILD_MARK_DST))

$(1)_$(2) : $(PRODUCT_SUBDIR)
$(PRODUCT_SUBDIR) : $(1)_$(2)-test $(1)_$(2)-mark $(BUILD_FILE) $(LANG_LIBRARY_FILE) $(ROOT_FILE) $(DEPLOY_TOOL)
	@echo "$(ECHO_PREFIX)[deploy] copy to $$@"
	python "$(DEPLOY_TOOL)" "$$@" \
	  --from "$(PROJECT_DIR)" $(patsubst $(PROJECT_DIR)/%,%,$(ROOT_FILE)) \
	  --from "$(SRC_DIR)" $(patsubst $(SRC_DIR)/%,%,$(LANG_LIBRARY_FILE)) \
	  --from "$(BUILD_SUBDIR)" $(patsubst $(BUILD_SUBDIR)/%,%,$(BUILD_FILE))
	@echo "$(ECHO_SUFFIX)"

DIST_ARCHIVES += $(SUBDIR_NAME).zip
$(1)_$(2)-dist : $(PRODUCT_SUBDIR).zip
$(PRODUCT_SUBDIR).zip : $(1)_$(2)-test $(1)_$(2)-mark $(LANG_LIBRARY_FILE) $(ROOT_FILE) $(DIST_TOOL)
	@echo "$(ECHO_PREFIX)[dist] zip to $$@"
	python "$(DIST_TOOL)" pack "$$@" \
	  --from "$(PROJECT_DIR)" $(patsubst $(PROJECT_DIR)/%,%,$(ROOT_FILE)) \
	  --from "$(SRC_DIR)" $(patsubst $(SRC_DIR)/%,%,$(LANG_LIBRARY_FILE)) \
	  --from "$(BUILD_SUBDIR)" $(patsubst $(BUILD_SUBDIR)/%,%,$(BUILD_FILE))
	@echo "$(ECHO_SUFFIX)"

$(1)_$(2)-mark : $(BUILD_MARK_DST)

$(1)_$(2)-test : test-init $(BUILD_JUPYTER_FILE)
ifneq ($(strip $(BUILD_JUPYTER_FILE)),)
	@echo "$(ECHO_PREFIX)[test] $(1)_$(2)"
	python "$(NOTEBOOK_CHECK)" $(BUILD_JUPYTER_FILE)
ifeq ($(2), ex)
	nbqa ruff $(BUILD_JUPYTER_FILE) --ignore=B007,F401,F841
else
	nbqa ruff $(BUILD_JUPYTER_FILE)
endif
	@echo "$(ECHO_SUFFIX)"
endif

$(BUILD_SUBDIR)/%.pdf : $(BUILD_SUBDIR)/%.ipynb
	@echo "$(ECHO_PREFIX)[ipynb -> pdf] $$@"
	jupyter nbconvert --to webpdf $$<
	@echo "$(ECHO_SUFFIX)"

$(BUILD_SUBDIR)/%.md : $(BUILD_SUBDIR)/%.ipynb
	@echo "$(ECHO_PREFIX)[ipynb -> md] $$@"
	jupyter nbconvert --to markdown $$<
	@echo "$(ECHO_SUFFIX)"

$(BUILD_SUBDIR)/%.html : $(BUILD_SUBDIR)/%.ipynb
	@echo "$(ECHO_PREFIX)[ipynb -> html] $$@"
	jupyter nbconvert --to html $$<
	@echo "$(ECHO_SUFFIX)"

$(BUILD_SUBDIR)/%.ipynb : $(SRC_DIR)/%.ipynb $(BUILD_TOOL) $(NOTEBOOK_CHECK) $(PROJECT_DIR)/.python-version $$$$(call asset_prerequisite,$(SRC_DIR)/$$$$*.ipynb,$$$$(@D),$(1))
	@echo "$(ECHO_PREFIX)[build] $$@"
	mkdir -p "$$(@D)"
	python "$(BUILD_TOOL)" "$$<" --output_dir "$$(@D)" --lang $(1) --mode $(2) --record-assets
	python "$(NOTEBOOK_CHECK)" "$$@" --is_build || { rm -f "$$@" "$$@.assets.sha256"; exit 1; }
	@echo "$(ECHO_SUFFIX)"

endef
$(foreach mode,$(MODES),$(foreach lang,$(LANGUAGES),$(eval $(call MACRO_LANG_MODE_BUILD,$(lang),$(mode)))))
