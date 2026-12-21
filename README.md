# Minecraft Protobuf Queries (MCPQ) Python Client Library

[![pypi](https://img.shields.io/pypi/v/mcpq)](https://pypi.org/project/mcpq/)
[![license: lgpl](https://img.shields.io/badge/license-LGPL-purple)](https://github.com/mcpq/mcpq-python?tab=License-1-ov-file#readme)
[![docs](https://img.shields.io/badge/docs-online-brightgreen)](https://mcpq.github.io/mcpq-python)
[![plugin](https://img.shields.io/github/v/release/mcpq/mcpq-plugin?label=plugin&color=%2300b9c6)](https://github.com/mcpq/mcpq-plugin/releases)
[![minecraft](https://img.shields.io/badge/minecraft-v1%2E21%2E1%2B-blue?color=%2300b9c6)](https://github.com/mcpq/mcpq-plugin?tab=readme-ov-file#versions)
[![downloads](https://img.shields.io/pypi/dm/mcpq)](https://pypi.org/project/mcpq/)
[![stars](https://img.shields.io/github/stars/mcpq/mcpq-python?style=social)](https://github.com/mcpq/mcpq-python)

This Python library is designed to control a Minecraft Java Server like [Paper](https://papermc.io/), or alternatively [Spigot](https://www.spigotmc.org/), running the **[mcpq plugin](https://github.com/mcpq/mcpq-plugin)**.

This library is heavily inspired by [MCPI](https://github.com/martinohanlon/mcpi) (and its corresponding plugin [RaspberryJuice](https://github.com/zhuowei/RaspberryJuice)) and attempts a more modern approach for communication between server and client that also works for more modern versions of Minecraft.

This library uses [Protocol Buffers](https://github.com/mcpq/mcpq-proto) and the [gRPC](https://grpc.io/) library and protocols to communicate with the [plugin](https://github.com/mcpq/mcpq-plugin) on the server.

Due to the use of the new type annotations **Python 3.10+** is required!


## Usage

After getting a [server](https://papermc.io/) and [compatible plugin](https://github.com/mcpq/mcpq-plugin?tab=readme-ov-file#versions) setup and running, the only thing left to do is to install the python library:

```bash
pip install mcpq
```
> Some of the extra features in `mcpq.tools` need additional dependencies, if you want to use them install with: `pip install mcpq[tools]`

Get coding and checkout [the docs](https://mcpq.github.io/mcpq-python/) for more examples!

```python
from mcpq import Minecraft, Vec3

mc = Minecraft()  # connect to server on localhost

mc.postToChat("Hello Minecraft!")
pos = Vec3(0, 0, 0)  # origin of world, coordinates x, y and z = 0
block = mc.getBlock(pos)  # get block at origin
mc.setBlock("obsidian", pos)  # replace block with obsidian
mc.postToChat("Replaced", block, "with obsidian at", pos)
```

A good place to start is the turtle module:

```python
from mcpq import Minecraft, Vec3
from mcpq.tools import Turtle

mc = Minecraft()  # connect to server on localhost
t = Turtle(mc)  # spawn turtle at player position
t.speed(10)

for i in range(4):
    t.fd(10).right(90)
```


## Documentation

You can explore the full documentation for the library by visiting [the docs](https://mcpq.github.io/mcpq-python/), which hosts the *latest released version*.

Only the most recent version of the documentation is published there. 
If you need to view older versions, you can use `git checkout vX.Y.Z` to switch to a desired release, then run `uv run nox -s serve_docs` to serve the `docs` folder locally at `localhost:8000`.

For documentation related to *non-tagged commits*, run `uv run nox -s docs serve_docs` to build and serve the docs, as the `docs` folder is only committed for tagged releases.


## Versions

First off, to see which version of the plugin is compatible with which **Minecraft version**, checkout [this Minecraft version table](https://github.com/mcpq/mcpq-plugin?tab=readme-ov-file#versions).

The three tuple `major.minor.patch` of the version refers to the following:

* major: [protocol version/tag](https://github.com/mcpq/mcpq-proto)
* minor: [plugin version/tag](https://github.com/mcpq/mcpq-plugin)
* patch: is incremented with patches and additional functionality of this library independend of protocol or plugin 

In other words, the first two numbers (`major.minor`) refer to the [plugin](https://github.com/mcpq/mcpq-plugin?tab=readme-ov-file#versions) version the library was written against.

> E.g. the Python library version 2.0.X would require plugin version 2.0 or newer

This Python library *should* work for any newer versions of the plugin if everything works out and no breaking changes are introduced, at least across *minor* versions (see [table](https://github.com/mcpq/mcpq-plugin?tab=readme-ov-file#versions)).
On the other hand, the library will most likely not work for older versions of the plugin, especially not across *major* versions.

TLDR; the first number (`major`) of library and plugin must be the same, and the plugin version must be at least the library's `major.minor` (e.g. library 2.0.3 works with any plugin 2.X); preferably use the newest versions of both.


## Build Instructions

The library is currently [published on PyPI](https://pypi.org/project/mcpq/). The package can be downloaded from there with `pip install mcpq`.

You can also install this package directly by using `pip install git+https://github.com/mcpq/mcpq-python.git@<tag/branch>` to install it directly from Github (`git` is required for this).
If you cloned the repository already then `pip install .` can be used.

Building the library locally can be done by using `uv build` (or `nox -s build`, which also checks the result with twine), which will build the wheel and dist packages in `dist/*`.
Afterwards the tar file can be installed with pip: `pip install mcpq-0.0.0.tar.gz`.

If you want to play around with the library itself you can also clone the repository as [git submodule](https://git-scm.com/book/en/v2/Git-Tools-Submodules).

If you want to rebuild the protobuf files, for example, because you switched to a new `major` version of the [protocol](https://github.com/mcpq/mcpq-proto), first clone the `proto` submodule with `git submodule update --init --recursive`, then `cd` into the directory and `git checkout <tag>` the version you want to use.
Afterwards you can use `nox -s proto` to re-build the stubs.


## Development

The project uses [uv](https://docs.astral.sh/uv/) for the environment, [nox](https://nox.thea.codes/) as task runner and [prek](https://github.com/j178/prek) (or pre-commit) for the commit hooks (ruff, fast tests):

```bash
uv sync                                 # create .venv with all development dependencies
prek install                            # install the commit hooks
uv run pytest --without-integration     # fast tests (no Minecraft server needed)
MCPQ_KEEP_SERVER=1 uv run nox -s smoke  # integration tests on the newest Paper server (downloaded once, kept running)
uv run nox                              # full matrix of Python, Minecraft, plugin and dependency versions (slow)
uv run nox -s typecheck                 # type check (basedpyright), fails only on errors not in .basedpyright/baseline.json
uv run nox -l                           # all sessions, including docs, proto, lark, build, bench, upload
```

On the newest Minecraft version, nox also installs a fake-player plugin ([FakePlayerPlugin](https://hangar.papermc.io/Janky-Development/FakePlayerPlugin), pinned version and hash in `noxfile.py`), so the tests that need an online player run without a real player.
`uv sync` installs the `dev` dependency group (pytest, nox, ruff, ...) by default.
Tasks run as nox sessions, each in its own environment, e.g. `uv run nox -s docs`; `uv run nox -s serve_docs` serves the built docs on `localhost:8000`.
`uv run nox -s proto` and `uv run nox -s lark` regenerate the gRPC stubs and the SNBT parser with the pinned tool versions (Python 3.10).

### Releasing

1. Bump the version in `pyproject.toml`.
2. `uv run nox -s docs build` builds the documentation into `docs/` and the packages into `dist/` (checked with twine).
3. Commit (including `docs/`) and tag the release.
4. `uv run nox -s upload -- testpypi` uploads to TestPyPI; after checking the package there, `uv run nox -s upload -- pypi` uploads to PyPI (tokens in `~/.pypirc`).


## License

[LGPLv3](LICENSE)

> Note: The *intent* behind the chosen license is to allow the licensed software to be *used* (without modification) in any type of project, even commercial or closed-source ones.
> However, if you make changes or modifications *to the licensed software itself*, those modifications must be shared under the same license.
> Checkout [this blog](https://fossa.com/blog/open-source-software-licenses-101-lgpl-license/) for an in-depth explanation.
