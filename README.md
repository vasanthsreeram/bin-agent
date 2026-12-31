# bin-agent

A coding agent small enough to fit in a QR code. It sends chat messages to an OpenAI-compatible endpoint, asks before running Bash, and returns the output to the conversation.

**The first QR contains the entire 1,585-byte Linux executable**, including the ELF headers, x86-64 control loop, shell helpers and JSON expressions. It contains no URL to download the program. The second holds the complete portable script.

| Linux x86-64 · 1,585 bytes | Portable Bash · 1,387 bytes |
|:---:|:---:|
| [![Linux executable in QR byte mode](qr/agent-linux-x86_64.png)](qr/agent-linux-x86_64.png) | [![Portable agent script in QR byte mode](qr/agent.png)](qr/agent.png) |

Use the original PNGs and a binary-safe decoder. Phone camera apps may treat binary data as text. [Verify or extract the bytes](#verify-the-qr-codes) before running them.

## Try it in a minute

For collaborators with access to this private repository, use GitHub CLI and Python 3.9 or newer. Install Bash, jq and curl 7.82+ first. The Linux ELF also uses GNU coreutils, including timeout.

```sh
gh repo clone lintware/bin-agent
cd bin-agent
python3 demo.py --native
```

This offline demo runs the platform binary against a temporary loopback server. Type `hello`, then `tool`. Review the proposed command and type `y` to run a fixed printf command or press Enter to decline. Type `/quit` to exit. The demo needs no key and uses scripted replies. Use `python3 demo.py` to try the portable version.

| Platform | What runs | Size |
|---|---|---:|
| Linux x86-64 | [ELF](bin/agent-linux-x86_64) emitted by the [byte writer](src/agent.py) | 1,585 B |
| macOS Apple Silicon | [Ad-hoc signed Mach-O](bin/agent-macos-arm64) with an [ARM64 launcher](src/mac.S) and embedded portable script | 33,504 B |
| macOS Intel, Apple Silicon or Linux with Bash | [Portable script](bin/agent) | 1,387 B |

On other architectures the demo falls back to the portable script. If macOS blocks the downloaded executable, inspect the source and rebuild locally with `make mac` using Xcode Command Line Tools. The Mac executable is not notarized.

## Connect a model

Use the portable version or the Mac build for a bearer-authenticated endpoint. Set the full Chat Completions URL and a model that supports non-streaming function calls. Provide OPENAI_API_KEY through your normal secret manager if required. This example assumes a model server already listening locally.

```sh
export URL=http://127.0.0.1:8000/v1/chat/completions
export MODEL=your-model-id
./bin/agent
```

Try asking it to make a single-file website in an empty working directory. The original Linux ELF accepts URL and MODEL and expects an unauthenticated local server or a separately configured trusted gateway. It does not add an authorization header. Providers requiring custom session headers also need a gateway. Credentials, gateways, operating-system utilities and remote model weights are excluded from the QR payload sizes.

**Approved commands run as your user without a sandbox.** Use a disposable, low-privilege environment. Inspect every command. Use HTTPS for remote endpoints. Conversation history and tool output go to the configured service. Keep secrets out of the working environment. A command may change files or access the network. The portable version has no command timeout.

The harness exposes a single Bash tool, accepts one tool call per response and caps captured output at 4,096 bytes. Session files normally disappear on exit. An interrupted process can leave temporary data behind. Terminal features, concurrent tool calls and persistent memory are outside this experiment.

## Tiny inference experiment

[![833-byte Linux neural classifier](qr/digit-linux-x86_64.png)](qr/digit-linux-x86_64.png)

The third QR contains [a separate 833-byte Linux x86-64 classifier](bin/digit-linux-x86_64). It includes all 416 signed 8-bit weights, a 15-input, 16-hidden-unit ReLU network, ten output scores, argmax and Linux I/O. The [byte writer](inference/build.py) emits the machine instructions directly. It runs without Python, libraries or a model file.

Pass fifteen pixels in row-major order. The rows below spell a 2.

```text
111
001
111
100
111
```

```sh
./bin/digit-linux-x86_64 111001111100111
# 2
python3 tests/digits.py
```

The ten [training glyphs](inference/train.py) are a toy dataset. All ten classify correctly. The tests also compare 256 random bitmaps against a Python reference to check numerical agreement. These checks do not establish accuracy on handwriting. The classifier cannot generate language or replace the coding agent’s remote model.

## Verify the QR codes

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install pillow zxing-cpp
python3 qr/verify.py --extract decoded
```

The verifier checks every decoded byte against the checked-in payload before writing it to a new directory. It never executes a payload. Compare the files against a trusted checkout before granting execute permissions.

## Rebuild

- `make linux` regenerates both Linux executables using only Python and the checked-in weights. Run `python3 inference/train.py` with NumPy installed to retrain.
- `make mac` embeds the portable script in the Apple Silicon executable.
- `make qr` uses qrencode in byte mode with medium error correction. Run `make verify` in the Python environment above.
- `make test` checks chat history, approval, rejection, blank input and EOF on the host. Linux x86-64 also runs the classifier tests.
- `shasum -a 256 -c SHA256SUMS` verifies the distributed artifacts. Rebuilding the Mac binary with a different toolchain may change its digest.

Released under the [MIT License](LICENSE).
