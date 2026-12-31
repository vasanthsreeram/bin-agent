.PHONY: linux mac qr verify test
linux:
	python3 src/agent.py
	python3 inference/build.py

mac:
	clang -arch arm64 src/mac.S -o bin/agent-macos-arm64
	codesign --verify --strict bin/agent-macos-arm64

qr:
	for f in agent agent-linux-x86_64 digit-linux-x86_64; do qrencode -8 -l M -s 7 -m 4 -o qr/$$f.png < bin/$$f || exit 1; done

verify:
	python3 qr/verify.py

test:
	python3 demo.py --test
	@if [ "$$(uname -sm)" = "Linux x86_64" ]; then python3 tests/digits.py; fi
