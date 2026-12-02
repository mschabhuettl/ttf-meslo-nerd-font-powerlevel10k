# Entry point for the COPR "make_srpm" SCM method:
#   make -f .copr/Makefile srpm outdir=<dir> spec=<spec>
srpm:
	rpm -q rpm-build >/dev/null || dnf -y install rpm-build
	$(MAKE) -f Makefile local-srpm OUTDIR=$(outdir)
