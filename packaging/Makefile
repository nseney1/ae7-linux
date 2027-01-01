.PHONY: package test-package package-desktop test-desktop-package

package:
	python3 packaging/build.py

test-package:
	$(MAKE) build/ae7-receiver-test
	python3 packaging/test_package.py Package

package-desktop:
	python3 packaging/build.py --desktop

test-desktop-package:
	python3 packaging/test_package.py DesktopPackage
