# Copyright (c) 2024 the fcp AUTHORS.
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Enum."""

from serde import serde, strict, field
from beartype.typing import Optional, List, Dict, Any
import math

from .metadata import MetaData


@serde(type_check=strict)
class Enumeration:
    """Enum member AST node."""

    name: str
    value: Optional[int]
    meta: Optional[MetaData] = field(default=None, skip=True)

    def __init__(
        self, name: str, value: Optional[int], meta: Optional[MetaData] = None
    ):
        self.name = name
        self.value = value
        self.meta = meta

    def reflection(self) -> Dict[str, Any]:
        """Reflection."""
        return {
            "name": self.name,
            "value": self.value,
            "meta": self.meta.reflection() if self.meta else None,
        }


@serde(type_check=strict)
class Enum:
    """Enum AST node.

    Somewhat similar to a C enum.
    """

    name: str
    enumeration: List[Enumeration]
    meta: Optional[MetaData] = field(default=None, skip=True)

    def __init__(
        self, name: str, enumeration: List[Enumeration], meta: Optional[MetaData] = None
    ):
        assert len(enumeration) != 0, f"Enum {name} as no values"
        self.name = name
        self.enumeration = enumeration
        self.meta = meta

    def get_packed_size(self) -> int:
        """Get packed enum size."""
        if self.is_signed():
            return self._signed_bits()
        m = self.max()
        if m == 1 or m == 0:
            return 1
        else:
            return math.floor(math.log2(m) + 1)

    def max(self) -> int:
        """Get max enum value."""
        return max(map(lambda e: e.value, self.enumeration), default=0)
    
    def min(self) -> int:
        """Get min enum value."""
        return min(map(lambda e: e.value, self.enumeration), default=0)

    def is_signed(self) -> bool:
        """An enum is signed when any of its values is negative."""
        return self.min() < 0

    def _signed_bits(self) -> int:
        """Two's complement bits needed to hold both the lowest and highest value."""
        lo, hi = self.min(), self.max()
        neg = (-lo - 1).bit_length() if lo < 0 else 0
        pos = hi.bit_length() if hi > 0 else 0
        return max(neg, pos) + 1

    def reflection(self) -> Dict[str, Any]:
        """Reflection."""
        return {
            "name": self.name,
            "enumeration": [
                enumeration.reflection() for enumeration in self.enumeration
            ],
            "meta": self.meta.reflection() if self.meta else None,
        }

    def __repr__(self) -> str:
        return "Enum name: {}".format(self.name)
