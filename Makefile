NAME := ttf-meslo-nerd-font-powerlevel10k
SPEC := $(NAME).spec
OUTDIR ?= $(CURDIR)/dist
TOPDIR := $(CURDIR)/build
COPR ?= mschabhuettl/$(NAME)
EVR := $(shell sed -n 's/^Version: *//p' $(SPEC))-$(shell sed -n 's/^Release: *\([0-9.]*\)%.*/\1/p' $(SPEC))

# Container runtime and image for the targets that run inside Fedora.
CONTAINER ?= podman
IMAGE ?= registry.fedoraproject.org/fedora:latest
PLATFORM ?=
RUN = $(CONTAINER) run --rm $(if $(PLATFORM),--platform $(PLATFORM)) -v "$(CURDIR)":/src:Z -w /src $(IMAGE)
DNF = dnf -y -q --setopt=install_weak_deps=False install

RPMBUILD = rpmbuild \
	--define "_topdir $(TOPDIR)" \
	--define "_sourcedir $(TOPDIR)/SOURCES" \
	--define "_srcrpmdir $(OUTDIR)" \
	--define "_rpmdir $(OUTDIR)" \
	--define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm"

.PHONY: srpm rpm lint test check copr-test clean local-sources local-srpm local-rpm

## Container targets (need podman or docker, nothing else)

srpm:
	$(RUN) bash -c '$(DNF) rpm-build make && make local-srpm'

rpm:
	$(RUN) bash -c '$(DNF) rpm-build make && make local-rpm'

lint:
	$(RUN) bash -c '$(DNF) rpm-build make rpmlint && make local-rpm && rpmlint $(SPEC) dist/*.rpm'

# Install the built package into a clean container and check the four faces.
test: rpm
	$(RUN) bash -c '$(DNF) fontconfig ./dist/$(NAME)-*.noarch.rpm && tests/check-fonts.sh'

check: lint test

# Install the published package from COPR into a clean container.
copr-test:
	$(RUN) bash -c '$(DNF) dnf5-plugins && dnf -y -q copr enable $(COPR) && $(DNF) fontconfig $(NAME) \
		&& rpm -q $(NAME) && rpm -q --qf "%{VERSION}-%{RELEASE}\n" $(NAME) | grep -q "^$(EVR)\.fc" && tests/check-fonts.sh'

clean:
	rm -rf build dist

## Local targets (run inside Fedora; also used by COPR through .copr/Makefile)

local-sources:
	rm -rf $(TOPDIR)
	mkdir -p $(TOPDIR)/SOURCES
	cp -p fonts/* licenses/* LICENSE $(TOPDIR)/SOURCES/

local-srpm: local-sources
	$(RPMBUILD) -bs $(SPEC)

local-rpm: local-sources
	$(RPMBUILD) -ba $(SPEC)
