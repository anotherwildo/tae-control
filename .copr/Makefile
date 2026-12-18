# Used by Fedora Copr's "make_srpm" build method:
#   make -f .copr/Makefile srpm outdir=<dir> spec=<spec>
# Builds a source RPM from the checked-out commit, taking the version from
# pyproject.toml. Two specs live in packaging/: tae-control.spec (the app,
# the default) and tae-control-plugin.spec (the CLAP/VST3 plugin).

TOP     := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' $(TOP)/pyproject.toml)
outdir  ?= $(TOP)/dist
# Copr passes spec=<the checkout folder> when no spec is named: use the app then.
SPEC    := $(if $(filter %.spec,$(spec)),$(spec),$(TOP)/packaging/tae-control.spec)
NAME    := $(basename $(notdir $(SPEC)))

srpm:
	dnf -y install git-core rpm-build
	git config --global --add safe.directory '*'
	mkdir -p $(outdir)
	git -C $(TOP) archive --format=tar.gz --prefix=$(NAME)-$(VERSION)/ \
		-o $(outdir)/$(NAME)-$(VERSION).tar.gz HEAD
	rpmbuild -bs $(SPEC) \
		--define "pkg_version $(VERSION)" \
		--define "_sourcedir $(outdir)" \
		--define "_srcrpmdir $(outdir)"

.PHONY: srpm
