<h1 align="center">hintconf</h1>

<p align="center">
  <b>The type hint is the parser.</b><br>
  A configuration framework that mixes into anything — including classes with their own metaclass.
</p>

<p align="center">
  <a href="https://github.com/AlanBlanchet/hintconf/actions/workflows/test.yml"><img alt="tests" src="https://github.com/AlanBlanchet/hintconf/actions/workflows/test.yml/badge.svg"></a>
  <img alt="python" src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue">
  <img alt="dependencies" src="https://img.shields.io/badge/runtime%20dependencies-0-brightgreen">
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

You declare fields as type hints. hintconf generates the constructor, coerces every value to
its annotated type, and stays out of your way — your classes can override anything and
inherit from any other library's classes.

```python
from hintconf import MyConf

class TrainConfig(MyConf):
    epochs: int = 10
    lr: float = 1e-3
    name: str = "run"

cfg = TrainConfig(epochs="50")     # strings coerce to the annotated type
assert cfg.epochs == 50 and isinstance(cfg.epochs, int)
```

That much every config library does. The difference is where it stops: in hintconf the
annotation parses **method arguments and `__call__` too**, the class carries **no metaclass**
so it composes with `torch.Tensor` and `ABC`, and a **string resolves to a subclass by name**
with no registry to maintain.

```bash
uv add git+https://github.com/AlanBlanchet/hintconf
pip install git+https://github.com/AlanBlanchet/hintconf
```

Zero runtime dependencies — `import hintconf` loads nothing outside the standard library, and
CI asserts it. Python 3.11+. `torch` and `pydantic` are optional extras, used only for
interop.

> Not published to PyPI yet — install from the repository, and pin a commit or tag for
> reproducible builds. The name `hintconf` is free on PyPI; the project was previously
> called `myconf`, which collides with an unrelated package of that name.

## What it does

| Capability | What it gives you |
| --- | --- |
| [Fields & coercion](#fields-defaults-and-coercion) | Annotation drives construction; recursive over `list` / `dict` / `tuple` / nested types |
| [Computed & lazy fields](#computed-and-lazy-fields--f) | `F(...)` — derived values, `on_use=True` laziness, `validate=`, `set_in_init=False` |
| [Method coercion](#method-arguments-coerce-too) | Every method, `*args`, `**kwargs`, return values — and `__call__` |
| [Blanket impls](#blanket-impls--the-method-a-class-earns-from-its-bounds) | Rust's `impl<T: A + B>` for Python — a method every class satisfying the bounds gains |
| [`parse()`](#parse--polymorphic-construction) | One coercion hook; string → subclass by name, dict → kwargs, list → positional |
| [Foreign bases](#mixing-into-any-base-class) | Mix into any third-party class, metaclass or not — `torch.Tensor`, `ABC`, ORMs |
| [Custom `__init__`](#value-types--normalize-then-hand-the-binding-back) | Normalize your input, hand binding back with `super().__init__()` |
| [Progressive types](#progressive-types--accepts--most_specific) | A type lattice — `most_specific()` picks the deepest subclass that applies |
| [Discovery](#discovery--no-hardcoding) | `discover("pkg.models")` — no manual registry, no `@register` |
| [Serialization](#serialization) | `config()` / `save` / `load`, recursive |
| [Pydantic interop](#pydantic-interop-no-subclassing) | Usable as a pydantic v2 field type / FastAPI model without inheriting `BaseModel` |
| [Generated stubs](#ide-support--generated-stubs) | `hintconf-stubs` emits `.pyi` so the IDE sees the generated constructor |

## Why not just pydantic / dataclasses / attrs

They solve a different half of the problem, and hintconf does not try to replace pydantic's
validation ecosystem. The trade is explicit:

| | hintconf | pydantic v2 | dataclasses | attrs |
| --- | --- | --- | --- | --- |
| Field coercion from the annotation | yes | yes | no | per-field `converter` |
| Method arguments coerced | every method + `__call__` | opt-in `@validate_call` | no | no |
| Composes with a foreign metaclass (`torch.Tensor`, `ABC`) | **yes — no metaclass** | no (`ModelMetaclass` conflicts) | yes | yes |
| String → subclass by name | built in (`parse`) | write a validator | no | no |
| Capability from type bounds | `Blanket` | — | — | — |
| Runtime dependencies | **0** | `pydantic-core` | stdlib | 0 |
| Validation ecosystem, raw speed | small, pure Python | large, Rust core | — | mature |

Reach for pydantic when you are validating untrusted data at an API edge. Reach for hintconf
when *your own class tree* should be type-driven — and especially when those classes must
also inherit from something else.

## Stats

Measured on this repo at the current commit (`uv run pytest`, `--cov=hintconf`, `wc -l`):

| Metric | Value |
| --- | --- |
| Source | 2,282 lines across 14 modules |
| Tests | 2,201 lines, 29 files, **170 tests** |
| Test-to-source ratio | 0.96 lines of test per line of source |
| Line coverage | 71% overall — core machinery 92–100% (`property_processing` 100%, `blanket` 97%, `methods` 94%, `init_generation` 92%); the remainder is display/formatting code in `base.py` |
| Runtime dependencies | **0** — CI asserts no third-party module is imported |
| Install footprint | 1 package |
| Python | 3.11 · 3.12 · 3.13, all tested in CI |
| Public API | 9 exported names |

## Built for agent-written code

Most config libraries were designed before an LLM was the thing filling in the config.
hintconf happens to land well there, for reasons that are structural rather than marketing:

**An agent emits strings and JSON. `parse()` is the one place that becomes typed objects.**
No adapter layer, no `model_validate` ceremony, no `isinstance` ladder:

```python
Trainer(**json.loads(agent_output))          # nested dicts, numeric strings — all coerced
Module.parse("ResNet18")                     # a name is enough; no registry to keep in sync
trainer.fit(data="imagenet-1k", epochs="10") # method arguments coerce on the way in
```

**One obvious way to declare a field.** The annotation *is* the declaration, the parser and
the validator. There is no `Field(...)` vs `Annotated` vs `model_config` decision to get
subtly wrong, and fewer degrees of freedom is exactly what keeps generated code correct.

**The IDE tells the agent the truth.** `hintconf-stubs` writes `.pyi` files carrying the
*generated* constructor, so an agent's language server sees real signatures instead of
`**kwargs` — including the argument types that accept a name string.

**Two failure modes an agent reliably hits, removed by construction:**

- *Forgetting the registry.* An agent adds a class and forgets to register it. `discover()`
  walks the package and `parse` resolves by name — there is nothing to forget.
- *Forgetting the combination.* An agent adds a class that satisfies two capabilities and
  never writes the method that needs both. A [`Blanket`](#blanket-impls--the-method-a-class-earns-from-its-bounds)
  declares it once against its bounds, and every satisfying class — including ones written
  later — has it, with refusals that name the missing bound rather than looking like a typo.

## Design principles

- **Type hints drive everything — fields *and* method arguments.** An annotation is a
  parser. Never hand-parse a value: assigning a field or calling a method coerces the
  value to its annotated type for you.
- **Mixes into any base class.** No custom metaclass, so there is *no metaclass conflict*
  with `torch.Tensor`, `ABC`, ORMs, etc. `MyConf` is a clean cooperative mixin.
- **Override anything.** Define your own `__init__`, `__new__`, methods, or dunders and
  hintconf respects them.
- **One coercion hook.** `parse()` is the single place all construction flows through.
  Override it to control how *any* value becomes an instance.
- **No hardcoding.** Name resolution and discovery use the class tree (`__subclasses__`),
  not manual registries.

---

## Fields, defaults, and coercion

```python
from pathlib import Path
from hintconf import MyConf

class Server(MyConf):
    host: str
    port: int = 8080
    root: Path = Path(".")
    debug: bool = False

s = Server(host="api", port="9000", debug="yes")
assert s.port == 9000           # "9000" -> int
assert s.debug is True          # "yes"  -> bool
assert isinstance(Server(host="x", root="/srv").root, Path)
```

Coercion is recursive over `list`, `dict`, `tuple`, and nested `MyConf` types:

```python
class Layer(MyConf):
    units: int = 64

class Net(MyConf):
    layers: list[Layer]

net = Net(layers=[{"units": 32}, {"units": "16"}])   # dicts -> Layer, "16" -> int
assert net.layers[1].units == 16
```

**Coercion rules** (the same for fields, method arguments, and return values):

- Already the right type → left untouched.
- A `Union`/`Optional` — written `Union[int, str]` / `Optional[int]` or with the
  `int | str` / `int | None` shorthand — keeps a value that already matches one of its
  members (it does not turn `"5"` into `5`); otherwise it tries each member in order.
- `list[T]`, `dict[K, V]`, `tuple[...]`, `set[T]` coerce their elements recursively.
- A value that cannot be coerced raises a **clear error** naming the value and target type —
  you never get a silently wrong type.

## Computed and lazy fields — `F`

`F` declares a field whose value is computed from `self`, or carries extra options.

```python
from hintconf import MyConf, F

class Box(MyConf):
    w: int = 2
    h: int = 3
    area: int = F(lambda self: self.w * self.h)               # computed
    expensive: str = F(lambda self: load(self), on_use=True)  # lazy, computed on first access

assert Box(w=4).area == 12
```

`F(set_in_init=False)` removes a field from the generated constructor — for values managed
elsewhere (a custom `__new__`, a method) or purely computed fields:

```python
class Model(MyConf):
    name: str = "m"
    weights: object = F(set_in_init=False)                          # set later, not an arg
    n_params: int = F(lambda self: count(self), set_in_init=False)  # computed, not an arg
```

`F(validate=...)` adds a constraint that runs *after* coercion — a one-liner, no extra
classes or decorators, and it still auto-coerces:

```python
class Pool(MyConf):
    workers: int = F(8, validate=lambda v: v > 0)

Pool(workers="4").workers   # 4  (coerced to int, then validated)
Pool(workers=-1)            # ValueError
```

## Method arguments coerce too

A type hint is a parser *everywhere* — not only on fields. Any method you define on a
MyConf class coerces its arguments to their annotated types (including resolving a string
to a subclass via `parse`), so you never hand-parse inside a method:

```python
class Trainer(MyConf):
    def fit(self, data: Dataset, epochs: int):
        ...                       # data is a Dataset, epochs is an int, already

Trainer().fit(data="imagenet-1k", epochs="10")   # -> Dataset(...), 10
```

This is what makes a fluent API natural — the argument is coerced, the method returns `self`:

```python
class Model(MyConf):
    ds: Dataset = None
    def data(self, dataset: Dataset):
        self.ds = dataset
        return self

ResNet18().data("imagenet-1k")    # the string is coerced to a Dataset
```

`__call__` participates like any other method, so a callable config (a metric, a transform)
leans on its hints instead of guarding every argument:

```python
class Metric(MyConf):
    def __call__(self, pred: Logits, target: Label) -> float:
        ...                       # both already parsed, no isinstance dance
```

## Blanket impls — the method a class earns from its bounds

Rust says `impl<T: Detection + Realtime> ... for T` once and every type satisfying both bounds
gains the methods. Python's MRO knows exactly the same thing and then throws it away, so the
combination gets hand-written per class — or never exists. `Blanket` keeps it:

```python
from hintconf import Blanket

@Blanket.provide("detect_realtime", Detection, Realtime)
def _(model, frames):
    return model.stream(frames)

DETR().detect_realtime(frames)     # DETR is a Detection and a Realtime — it has the method
hasattr(DETR, "detect_realtime")   # True: the impl is a statement about the type
```

It reaches classes defined **before** the declaration and classes defined after. A class
missing a bound is refused *by name*, so an unmet requirement never reads like a typo:

```python
Offline().detect_realtime(frames)
# AttributeError: Offline has no 'detect_realtime': 'detect_realtime' is provided
# for Detection, Realtime, and Offline is not Realtime
```

A `{placeholder}` in the name makes the impl generic over a typed value — one declaration,
a method per parameter combination, none of them enumerated. The parameter is parsed by the
same type hints as everything else, so a value that cannot work says so:

```python
@Blanket.provide("translate_from_{source}_to_{target}", Translator, source=Lang, target=Lang)
def _(model, text, source, target):
    return model.run(text, source, target)

model.translate_from_fr_to_en("bonjour")    # source=Lang("fr"), target=Lang("en")
model.translate_from_fr_to_klingon          # TypeError: 'klingon' is not a valid Lang
```

## `parse()` — polymorphic construction

`parse` is the one hook all coercion uses. The default resolves a **string to a subclass by
name** (zero boilerplate), builds from a `dict` (kwargs) or `list`/`tuple` (positional), and
passes instances through.

```python
class Module(MyConf):
    depth: int = 0

class ResNet18(Module):
    depth: int = 18

Module.parse("ResNet18")        # -> ResNet18()      (resolved by name, no registry)
ResNet18.parse({"depth": 50})   # -> ResNet18(depth=50)
```

Because field assignment routes through `parse`, a string annotated as a `MyConf` type is
auto-resolved:

```python
class Trainer(MyConf):
    model: Module

Trainer(model="ResNet18").model      # -> ResNet18 instance
```

**Override `parse` to fully control coercion** (e.g. a `Dataset` that dispatches on the
string shape):

```python
class Dataset(MyConf):
    source: str = ""
    kind: str = "unknown"

    @classmethod
    def parse(cls, value):
        if isinstance(value, str):
            if value.startswith("http"):                return cls(source=value, kind="url")
            if value.startswith(".") or "/" in value:   return cls(source=value, kind="path")
            return cls(source=value, kind="name")
        return super().parse(value)

Dataset.parse("https://x.zip").kind   # "url"
Dataset.parse("./data").kind          # "path"
Dataset.parse("ImageNet-1k").kind     # "name"
```

## Mixing into any base class

`MyConf` composes with any foreign base — including ones with their own metaclass — and runs
the parent's `__init__` before assigning fields.

```python
class Connection:                       # a plain third-party class
    def __init__(self, host, port=80):
        self.host, self.port = host, port
    def url(self): return f"{self.host}:{self.port}"

class Service(MyConf, Connection):      # inherit behavior for free
    retries: int = 3

s = Service(host="api", port=8080, retries=5)
s.url()        # "api:8080"  (inherited)
s.retries      # 5           (hintconf field, type-converted)
```

### Subclassing `torch.Tensor` (or any `__new__`-based type)

No metaclass conflict, and a custom `__new__` owns the positional args while fields bind from
keywords — so most cases need **zero** extra code:

```python
import torch
from hintconf import MyConf

class Image(MyConf, torch.Tensor):
    channel_first: bool = True

img = Image([1.0, 2.0, 3.0])     # torch builds the tensor; field defaults apply
img.sum()                        # full tensor behavior
img.channel_first                # True
```

To pass field values at construction of a tensor subclass, add a tiny `__new__` (torch's
native `__new__` rejects unknown kwargs):

```python
class Image(MyConf, torch.Tensor):
    channel_first: bool = True

    @staticmethod
    def __new__(cls, data, **kwargs):
        return torch.as_tensor(data).as_subclass(cls)

Image([1.0, 2.0], channel_first=False).channel_first   # False
```

## Override anything

A user-defined `__init__`, method, or dunder always wins:

```python
class Custom(MyConf):
    x: int = 1
    def __init__(self, x: int = 5):
        self.x = x * 2            # still type-converted on assignment
    def config(self):
        return {"overridden": True}

Custom().x          # 10
```

…and it is **inherited** like any other method — a subclass never silently replaces it with a
generated one.

### Value types — normalize, then hand the binding back

A hand-written `__init__` does not have to bind fields by hand. `super().__init__()` *is* the
generated binder, so a value type normalizes its input and lets the framework do the parsing
and assignment — including for fields its subclasses add later:

```python
class Lang(MyConf):
    code: str = ""
    def __init__(self, code, **kwargs):
        super().__init__(code=code.strip().lower(), **kwargs)

Lang(" FR ") == Lang("fr")        # True

class Regional(Lang):
    region: str = ""

Regional(" FR ", region="alps").code    # "fr" — the inherited __init__ still normalizes
```

## Progressive types — `accepts()` / `most_specific()`

Build a type *lattice* where the right subclass is chosen for a given value. Override
`accepts`; `most_specific` returns the deepest subclass that applies. (Re-tagging the
instance — e.g. `tensor.as_subclass(...)` — is the caller's job, so torch stays out of hintconf.)

```python
class Shape(MyConf): ...

class Image2D(Shape):
    @classmethod
    def accepts(cls, v): return getattr(v, "ndim", None) in (2, 3)

class RGBImage(Image2D):
    @classmethod
    def accepts(cls, v): return getattr(v, "ndim", None) == 3

Shape.most_specific(x3d)   # -> RGBImage
Shape.most_specific(x2d)   # -> Image2D   (an op that drops a channel "degrades" the type)
```

## Discovery — no hardcoding

Keep each class in its own module; `discover` imports a package's submodules so `parse`
resolves them by name without any manual registry or `@register`.

```python
from hintconf import discover

discover("myproject.models")          # imports every submodule
Module.parse("ResNet18")              # now resolvable
```

## Serialization

```python
cfg.config()                 # -> nested dict (MyConf -> dict, Path -> str, recursively)
cfg.save("cfg.json")         # writes config() as JSON
TrainConfig.load("cfg.json") # rebuilds the instance
```

## Pydantic interop (no subclassing)

Any `MyConf` class works as a field type / validated type in pydantic v2, `TypeAdapter`, and
FastAPI — without inheriting `BaseModel` (so torch interop and overrides are preserved):

```python
from pydantic import BaseModel

class Request(BaseModel):
    cfg: TrainConfig            # validated & coerced via hintconf's parse()

Request(cfg={"epochs": 5}).cfg.epochs   # 5
```

## IDE support — generated stubs

Because the constructor is generated at runtime, generate a `.pyi` so editors see it:

```bash
hintconf-stubs path/to/models.py        # writes models.pyi
```

The generated stub shows, to *external* callers, exactly what coercion accepts:

- **`__init__` and method parameters** typed as a MyConf class widen to
  `Union[T, str, dict, list, tuple]` — so the editor accepts a subclass **name**
  (`fit("resnet18")`), a dict, or an instance, matching what `parse()` coerces at runtime.
- **methods and properties** are emitted with their (widened) signatures and return types.
- the class is declared with its **real bases**, so an instance surfaces every method it
  inherits from mixins and foreign bases (e.g. `torch.Tensor`).

The source file stays clean (editors read the real annotations in-file); the `.pyi` only
shapes what *importers* see. Also available programmatically:
`from hintconf import generate_stub, write_stub, stub_for_class`.

---

## Building a domain layer on hintconf (recipe)

This is the pattern an AI/ML layer (models, datasets, modalities) can follow — note how
little each concrete class has to write:

```python
# base.py — declare capabilities as mixins
class Model(MyConf):           # `Model.parse("ResNet18")` resolves any subclass by name
    ...

class Classification(MyConf):  # capability mixin
    @property
    def classes(self): ...     # available to any dataset that inherits it

# resnet.py — a concrete model writes nothing special
class ResNet18(Model):
    depth: int = 18

# cifar.py — classification capability via plain inheritance
class Cifar10(Dataset, Classification):
    path: str = "uoft-cs/cifar10"
```

- **Polymorphic construction** → `Model.parse(name)` / `Dataset.parse(path_or_url_or_name)`
  (override `parse` per domain).
- **Capabilities** → inherit a mixin (`Classification` ⇒ `.classes`); no flags, no magic.
- **Capability *combinations*** → `Blanket.provide(name, *bounds)`; every class that already
  satisfies the bounds gains the method, so the combination never goes unwritten.
- **Tensor-backed types** → `class Image(MyConf, torch.Tensor)`; the lattice
  (`accepts`/`most_specific`) re-specializes after shape-changing ops.
- **Registries** → `discover("yourpkg.models")`; never hand-maintain a name map.
- **Config in/out** → `config()`, `save`/`load`, and pydantic interop come for free.

Run the tests with `uv run pytest`.

## How this repo is developed

hintconf is written largely by coding agents, under a loop designed so that "an agent wrote
it" is a statement about *throughput*, not about how much you should trust the result. The
control is not the model — it is the gate around it:

- **One instruction file, three names.** `AGENTS.md` is the body; `CLAUDE.md` and
  `.github/copilot-instructions.md` are symlinks to it. Claude Code, Codex and Copilot read
  the same rules, so the conventions cannot drift per tool:
  `CLAUDE.md -> AGENTS.md`, `.github/copilot-instructions.md -> ../AGENTS.md`.
- **A bug becomes a failing test before it becomes a fix.** The rule is in `AGENTS.md` and
  it is the first thing every iteration does: reproduce in `test/`, watch it fail, then fix.
- **No issue closes without a regression test naming it.** Issues [#3](https://github.com/AlanBlanchet/hintconf/issues/3)–[#6](https://github.com/AlanBlanchet/hintconf/issues/6)
  each closed citing the commit and the test that pins the behaviour; the tests outlive the
  conversation that produced them.
- **One PR per fix, and CI is the referee** — the suite runs on 3.11/3.12/3.13, plus a job
  that installs the package alone and asserts it imports nothing third-party.

The honest version of the claim: agents move fast and are confidently wrong at a
predictable rate, so the value is in the parts they cannot talk their way past — a failing
test, a green suite, a diff you can read. That is what the 170 tests are for.

## Issues

Found a bug? Please [open an issue](https://github.com/AlanBlanchet/hintconf/issues)
with a minimal `MyConf` repro — the smallest class and call that triggers it.
