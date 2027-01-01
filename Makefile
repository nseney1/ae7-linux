export BLOOD_CC := clang-19
export BLOOD_CPU := generic

.PHONY: reproducible reproducible-desktop all test lint isolation isolation-fixtures isolation-previews package test-package
all: build/ae7

build:
	mkdir -p $@

build/version.blood: packaging/debian/changelog packaging/version.awk | build
	@set -e; content=$$(LC_ALL=C awk -f packaging/version.awk $<); \
		output=$$(mktemp build/.version.XXXXXXXX); \
		printf '%s\n' "$$content" > "$$output"; mv -- "$$output" "$@"

# Blood leaves an identical cached executable's mtime unchanged.
build/ae7: Makefile package.blood build/version.blood $(wildcard src/*.blood) | build
	blood build --offline -o $@
	test -x "$@" && touch --no-create --no-dereference "$@"

.PHONY: desktop test-desktop isolation-desktop package-desktop test-desktop-package
desktop: build/ae7-desktop

build/ae7-desktop: Makefile package.blood build/version.blood $(wildcard src/*.blood integration/*.blood) | build
	blood build --offline ae7.desktop.main -o $@
	test -x "$@" && touch --no-create --no-dereference "$@"

test-desktop: desktop build/ae7 build/sound.so
	python3 -B tools/check_docs.py --desktop
	python3 tests/desktop.py

isolation-desktop: desktop build/ae7
	python3 tests/isolation.py --desktop

build/sound.so: tests/sound.c | build
	clang-19 -std=gnu11 -Wall -Wextra -Werror -fPIC -shared $< -ldl -o $@

build/pcm.so: tests/pcm.c | build
	clang-19 -std=gnu11 -Wall -Wextra -Werror -fPIC -shared $< -ldl -lasound -o $@

build/analysis_io.so: tests/analysis_io.c | build
	clang-19 -std=gnu11 -Wall -Wextra -Werror -fPIC -shared $< -o $@

.PHONY: test-analysis test-quality test-quality-packages
test-analysis: build/ae7 build/analysis_io.so build/pcm.so
	python3 -B tests/analysis.py
	python3 -B tests/analysis_trace.py
	python3 -B tests/analysis_cost.py --test

test-quality: build/ae7 build/sound.so build/analysis_io.so build/pcm.so
	python3 -B tests/peaks.py
	python3 -B tests/band.py
	python3 -B tests/ideal.py
	python3 -B tests/spectrum.py
	python3 -B tests/file_spectrum.py
	python3 -B tests/render.py
	python3 -B tests/resample.py
	python3 -B tests/response.py
	python3 -B tests/loudness.py
	python3 -B tests/filter.py
	python3 -B tests/convolution.py
	python3 -B tests/export.py
	python3 -B tests/dynamics.py
	python3 -B tests/headphone.py
	python3 -B tests/spatial.py
	python3 -B tests/codecs.py
	python3 -B tests/restoration.py
	python3 -B tests/overlap.py
	python3 -B tests/batches.py
	python3 -B tests/period.py
	python3 -B tests/authority.py
	python3 -B tests/quality_cost.py --test
	python3 -B tests/quality_evidence_tests.py
	python3 -B tests/quality_matrix_tests.py

test-quality-packages: build/ae7 build/ae7-desktop
	python3 -B tests/quality_scope_tests.py

build/ae7-receiver-test: Makefile package.blood build/version.blood $(wildcard src/*.blood) tests/receiver.blood.in tests/build_receiver.py tests/sound.c tests/pcm.c | build
	python3 tests/build_receiver.py
	test -x "$@" && touch --no-create --no-dereference "$@"

.PHONY: test-corpus check-docs
check-docs: build/ae7
	python3 -B tools/check_docs.py
	python3 -B tools/corpus.py check --complete
	python3 -B tests/qualification.py cli

test-corpus:
	python3 -B tests/test_corpus.py

test: build/ae7 build/sound.so build/pcm.so build/ae7-receiver-test test-corpus check-docs test-analysis test-quality
	python3 -B tests/test_check_docs.py
	blood test
	python3 tests/cli.py
	python3 tests/route.py
	python3 tests/pcm.py
	python3 tests/measure.py
	python3 tests/reference.py
	python3 tests/effects.py
	python3 tests/recording.py
	python3 tests/speakers.py
	python3 tests/optical.py
	python3 tests/trace_tests.py
	python3 tests/cpu_tests.py
	python3 tests/lifecycle_tests.py
	python3 tests/qualification_tests.py
	python3 -m unittest discover -s kernel -p 'test_*.py'

lint: build/version.blood
	blood check
	blood lint

isolation: build/ae7
	python3 tests/isolation.py

isolation-previews: build/ae7
	python3 tests/isolation.py --previews

# Optional Linux trace harness. The simulated apply commands cannot see
# host sound devices, sysfs, sockets, a writable checkout or a user home.
isolation-fixtures: build/ae7 build/sound.so build/pcm.so build/ae7-receiver-test
	bwrap --unshare-all --die-with-parent --clearenv --setenv PATH /usr/bin:/bin \
		--ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib \
		--symlink usr/lib64 /lib64 --ro-bind /etc/ld.so.cache /etc/ld.so.cache \
		--dev /dev --proc /proc --tmpfs /tmp --ro-bind "$(CURDIR)/tests" /work/tests \
		--ro-bind "$(CURDIR)/build" /work/build --chdir /work -- \
		/bin/sh -ec 'python3 -B tests/isolated_transfers.py && python3 -B tests/analysis_trace.py --isolated'

package test-package: build/ae7
	$(MAKE) -f packaging/Makefile $@

package-desktop: desktop
	$(MAKE) -f packaging/Makefile $@

test-desktop-package: desktop build/ae7
	$(MAKE) -f packaging/Makefile $@

reproducible:
	python3 tests/reproducible.py

reproducible-desktop:
	python3 tests/reproducible.py --with-desktop

.PHONY: qualification qualification-desktop
qualification: build/ae7
	python3 tests/qualification.py cli

qualification-desktop: desktop
	python3 tests/qualification.py desktop
