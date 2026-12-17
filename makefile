IMAGE := mathematiguy/te-wiki-o-te-reo
UID ?= $$(id -u)
GID ?= $$(id -g)
TAG ?= latest
RUN ?= docker run -it --rm $(PORT) -v $$(pwd):/work -w /work -u $(UID):$(GID)
RUN_IMAGE ?= $(RUN) $(IMAGE):$(TAG)
PORT ?=

all: web-build

web_server: PORT=-p 8000:8000
web_server:
	(cd D3 && $(RUN_IMAGE) python3 -m http.server)

JUPYTER_PASSWORD ?= jupyter
JUPYTER_PORT ?= 8888
.PHONY: jupyter
jupyter: UID=root
jupyter: GID=root
jupyter: 
	$(RUN) \
		-p $(JUPYTER_PORT):$(JUPYTER_PORT) \
		-e NB_UID=$$UID \
		-e NB_UID=$(shell id -u) \
		-e NB_GID=$(shell id -g) \
		$(IMAGE)  \
		jupyter lab \
		--allow-root \
		--port $(JUPYTER_PORT) \
		--NotebookApp.password=$(shell $(RUN_IMAGE) \
			python -c \
			"from IPython.lib import passwd; print(passwd('$(JUPYTER_PASSWORD)'))"\
			)

.PHONY: docker
docker:
	docker build --tag $(IMAGE):latest .

# --- Analysis pipeline (dvc.yaml) ------------------------------------------
ANALYSIS_IMAGE ?= $(IMAGE)-analysis
ANALYSIS_RUN ?= docker run -i $(WEB_TTY) --init --rm -v $$(pwd):/code -w /code \
	-u $$(id -u):$$(id -g) -e HOME=/tmp -e USER=analysis -e LOGNAME=analysis $(ANALYSIS_IMAGE):latest

.PHONY: analysis-docker repro dvc-status analysis-test analysis-shell
analysis-docker:
	docker build --tag $(ANALYSIS_IMAGE):latest -f containers/analysis.Dockerfile .

repro:
	$(ANALYSIS_RUN) dvc repro

dvc-status:
	$(ANALYSIS_RUN) dvc status

analysis-test:
	$(ANALYSIS_RUN) python3 -m pytest -q tests

analysis-shell:
	$(ANALYSIS_RUN) bash

# --- Reports (reports/, LaTeX) --------------------------------------------
# Render every LaTeX document under reports/ to a PDF beside it (only those whose .tex is newer than
# the PDF; `make -B reports` rebuilds all), in the LaTeX container (containers/latex.Dockerfile).
# Their numbers come from DVC outputs (outputs/**/numbers.json, from `make repro`) through inline
# Python (PythonTeX, reports/values.py). TEXINPUTS finds
# reports/pumotomoto.sty from each subdirectory. PDFs are not committed.
LATEX_IMAGE ?= $(IMAGE)-latex
LATEX_RUN ?= docker run -i $(WEB_TTY) --init --rm -v $$(pwd):/code -w /code \
	-u $$(id -u):$$(id -g) -e HOME=/tmp -e TEXINPUTS=/code/reports: $(LATEX_IMAGE):latest
REPORT_TEX := $(shell find reports -name '*.tex' -not -name '.*')
REPORT_PDF := $(REPORT_TEX:.tex=.pdf)

.PHONY: latex-docker reports reports-watch clean-reports
latex-docker:
	docker build --tag $(LATEX_IMAGE):latest -f containers/latex.Dockerfile .

reports: $(REPORT_PDF)

REPORT_NUMBERS := $(shell find outputs -name numbers.json 2>/dev/null)
# Reports about the website's code (reports/web/) read web/ too
REPORT_WEB := $(shell find web/src web/index.html -type f 2>/dev/null)

reports/%.pdf: reports/%.tex reports/pumotomoto.sty reports/pmnumbers.sty reports/values.py $(REPORT_NUMBERS) $(REPORT_WEB)
	$(LATEX_RUN) bash reports/build.sh $<

# Rebuild a report whenever its .tex changes (entr; Ctrl-C stops)
reports-watch:
	$(LATEX_RUN) sh -c "find reports -name '*.tex' | entr -n bash reports/build.sh /_"

# Delete what LaTeX leaves besides the PDFs (by extension, so failed builds are caught too)
REPORT_BYPRODUCTS := aux fdb_latexmk fls log out toc xdv synctex.gz pytxcode pytxlog
clean-reports:
	find reports -type f \( $(foreach e,$(REPORT_BYPRODUCTS),-name '*.$(e)' -o) -false \) -print -delete

# --- Web front end (web/) -------------------------------------------------
WEB_IMAGE ?= $(IMAGE)-web
WEB_TTY := $(shell [ -t 0 ] && echo -t)
WEB_RUN ?= docker run -i $(WEB_TTY) --init --rm -v $$(pwd)/web:/work/web -w /work/web \
	-u $$(id -u):$$(id -g) -e HOME=/tmp $(WEB_PORT) $(WEB_IMAGE):latest
WEB_PORT ?=

.PHONY: web-docker web-install web-dev web-build web-preview web-test web-check
web-docker:
	docker build --tag $(WEB_IMAGE):latest web

web/node_modules: web/package.json web/package-lock.json
	$(WEB_RUN) npm ci --no-fund --no-audit
	touch web/node_modules

web-install: web/node_modules

web-dev: WEB_PORT=-p 5173:5173
web-dev: web/node_modules
	$(WEB_RUN) npm run dev

web-build: web/node_modules
	$(WEB_RUN) npm run build

web-preview: WEB_PORT=-p 4173:4173
web-preview: web-build
	$(WEB_RUN) npm run preview

web-test: web/node_modules
	$(WEB_RUN) npm test

web-check: web/node_modules
	$(WEB_RUN) npm run check

.PHONY: enter
enter: UID = root
enter: GID = root
enter:
	$(RUN_IMAGE) bash

inspect_variables:
	@echo IMAGE:     $(IMAGE)
	@echo UID:       $(UID)
	@echo GID:       $(GID)
	@echo RUN:       $(RUN)
	@echo RUN_IMAGE: $(RUN_IMAGE)
