from hintconf import MyConf
from pathlib import Path
from typing import Union

class SimpleClass(MyConf):
    name: str
    value: int
    enabled: bool
    def __init__(self, name: str = ..., value: Union[int, str] = ..., enabled: Union[bool, str] = ...) -> None:
        """Construct a SimpleClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            name: str
            value: int
            enabled: bool
        """
    @classmethod
    def parse(cls, value) -> SimpleClass: ...

class NestedClass(MyConf):
    x: int
    y: str
    def __init__(self, x: Union[int, str] = ..., y: str = ...) -> None:
        """Construct a NestedClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            x: int
            y: str
        """
    @classmethod
    def parse(cls, value) -> NestedClass: ...

class ComplexClass(MyConf):
    path: Path
    nested: NestedClass
    def __init__(self, path: Union[Path, str] = ..., nested: Union[NestedClass, str, dict, list, tuple] = ...) -> None:
        """Construct a ComplexClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            path: Path
            nested: NestedClass
        """
    @classmethod
    def parse(cls, value) -> ComplexClass: ...

class DisplayClass(MyConf):
    name: str
    count: int
    visible: bool
    def __init__(self, name: str = ..., count: Union[int, str] = ..., visible: Union[bool, str] = ...) -> None:
        """Construct a DisplayClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            name: str
            count: int
            visible: bool
        """
    @classmethod
    def parse(cls, value) -> DisplayClass: ...

class IndentationClass(MyConf):
    level: int
    nested: DisplayClass
    def __init__(self, level: Union[int, str] = ..., nested: Union[DisplayClass, str, dict, list, tuple] = ...) -> None:
        """Construct a IndentationClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            level: int
            nested: DisplayClass
        """
    @classmethod
    def parse(cls, value) -> IndentationClass: ...

class FunctionClass(MyConf):
    base: str
    base_value: int
    computed: str
    formatted: str
    lazy_prop: str
    def __init__(self, base: str = ..., base_value: Union[int, str] = ..., computed: str = ..., formatted: str = ..., lazy_prop: str = ...) -> None:
        """Construct a FunctionClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            base: str
            base_value: int
            computed: str
            formatted: str
            lazy_prop: str
        """
    @classmethod
    def parse(cls, value) -> FunctionClass: ...

class BaseClass(MyConf):
    base_field: str
    shared_field: str
    def __init__(self, base_field: str = ..., shared_field: str = ...) -> None:
        """Construct a BaseClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            base_field: str
            shared_field: str
        """
    @classmethod
    def parse(cls, value) -> BaseClass: ...

class ChildClass(BaseClass):
    child_field: str
    shared_field: str
    base_field: str
    def __init__(self, child_field: str = ..., shared_field: str = ..., base_field: str = ...) -> None:
        """Construct a ChildClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            child_field: str
            shared_field: str
        """
    @classmethod
    def parse(cls, value) -> ChildClass: ...

class FBaseClass(MyConf):
    base: str
    computed_base: str
    def __init__(self, base: str = ..., computed_base: str = ...) -> None:
        """Construct a FBaseClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            base: str
            computed_base: str
        """
    @classmethod
    def parse(cls, value) -> FBaseClass: ...

class FChildClass(FBaseClass):
    child: str
    computed_child: str
    base: str
    computed_base: str
    def __init__(self, child: str = ..., computed_child: str = ..., base: str = ..., computed_base: str = ...) -> None:
        """Construct a FChildClass. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            child: str
            computed_child: str
        """
    @classmethod
    def parse(cls, value) -> FChildClass: ...

class A(MyConf):
    value: int
    name: str
    def __init__(self, value: Union[int, str] = ..., name: str = ...) -> None:
        """Construct a A. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            value: int
            name: str
        """
    @classmethod
    def parse(cls, value) -> A: ...

class B(MyConf):
    enabled: bool
    count: int
    def __init__(self, enabled: Union[bool, str] = ..., count: Union[int, str] = ...) -> None:
        """Construct a B. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            enabled: bool
            count: int
        """
    @classmethod
    def parse(cls, value) -> B: ...

class C(MyConf):
    a_config: A
    b_config: B
    def __init__(self, a_config: Union[A, str, dict, list, tuple] = ..., b_config: Union[B, str, dict, list, tuple] = ...) -> None:
        """Construct a C. Each argument is coerced to its annotated type: a name string resolves to a matching subclass, and dict / list / tuple build nested values.

        Args:
            a_config: A
            b_config: B
        """
    @classmethod
    def parse(cls, value) -> C: ...
