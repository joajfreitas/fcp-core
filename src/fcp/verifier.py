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

"""Verifier."""

from beartype.typing import Callable, NoReturn, Dict, Optional, Any, Tuple
from .result import Ok, Result
from .maybe import catch
from .error import FcpError, error
from .types import Nil
from .specs.v2 import FcpV2
from .specs.impl import Impl
from .specs.struct_field import StructField
from .specs.struct import Struct
from .specs.enum import Enum
from .specs.device import Device


class Verifier:
    """Verifies fcp AST.

    Allows registering custom checks via the register decorator.
    """

    def __init__(self) -> None:
        """Construct a Verifier."""
        self.categories = [
            "struct",
            "field",
            "enum",
            "impl",
            "signal_block",
            "type",
            "device",
            "uncategorized",
        ]
        self.checks: Dict[str, Callable] = {
            category: [] for category in self.categories
        }

    def register(self, function: Callable, category: Optional[str] = None) -> NoReturn:
        """Register a check in the verifier. Optionally, the check can be categorized.

        Available categories:

        * struct
        * field
        * enum
        * impl
        * signal_block
        * type
        * device

        """
        if category is None:
            self.checks["uncategorized"].append(function)
            return

        if category not in self.categories:
            raise ValueError(f"Invalid category: {category}")
        self.checks[category].append(function)

    @catch
    def run_checks(self, category: str, fcp: FcpV2) -> Result[Nil, FcpError]:
        """Run check for a category."""
        for check in self.checks.get(category) or []:
            for node in fcp.get(category).attempt():
                check(fcp, fcp, node).attempt()

        return Ok(())

    @catch
    def verify(self, fcp: FcpV2) -> Result[Nil, FcpError]:
        """Run the checks."""
        for category in self.categories:
            self.run_checks(category, fcp).attempt()

        return Ok(())


def register(verifier: Verifier, category: Optional[str] = None) -> Callable:
    """Register a check. Function decorator.

    :param Verifier verifier: The verifier object where the check will be registered.
    :param Optional[str] category: Verification category. Determines which object type is given to the decorated function.

    Categories can be:

        * struct
        * field
        * enum
        * impl
        * signal_block
        * type
        * device

    Each category correspondes to a fcp node type. Exception for 'type' which is an union of 'struct' and 'enum' categories.

    .. code-block:: python

        @register(verfier, 'struct')
        def verify_struct_name(self: Verifier, fcp: FcpV2, struct: Struct):
            return struct.name == "mandatory_name"
    """

    def decorator(f: Callable) -> Callable:
        verifier.register(f, category)
        return f

    return decorator


def make_general_verifier() -> Verifier:
    """Create verifier that applies verication rules valid for any fcp schema."""
    general_verifier = Verifier()

    @register(general_verifier, "type")  # type: ignore
    def check_duplicate_typenames(
        self: Any, fcp: FcpV2, type: Any
    ) -> Result[Nil, FcpError]:
        matches = [t for t in fcp.get_types() if t.name == type.name]
        if len(matches) > 1:
            # get_types groups structs before enums, regardless of source order.
            if (
                all(t.meta for t in matches)
                and len({t.meta.filename for t in matches}) == 1
            ):
                matches.sort(key=lambda t: t.meta.start_pos)
            return error("Duplicate type names", node=matches[1])
        return Ok(())

    @register(general_verifier, "impl")  # type: ignore
    def check_duplicate_impl(
        self: Any, fcp: FcpV2, left: Impl
    ) -> Result[Nil, FcpError]:
        matches = [
            impl
            for impl in fcp.impls
            if impl.name == left.name and impl.protocol == left.protocol
        ]
        if len(matches) > 1:
            return error("Duplicate impls", node=matches[1])
        return Ok(())

    @register(general_verifier, "field")  # type: ignore
    def check_duplicate_struct_fields(
        self: Any, fcp: FcpV2, left: Tuple[Struct, StructField]
    ) -> Result[Nil, FcpError]:
        struct, left_signal = left
        matches = [field for field in struct.fields if field.name == left_signal.name]
        if len(matches) > 1:
            return error("Duplicate fields", node=matches[1])
        return Ok(())

    @register(general_verifier, "struct")  # type: ignore
    def check_struct_contains_struct_fields(
        self: Any, fcp: FcpV2, struct: Struct
    ) -> Result[Nil, FcpError]:
        if len(struct.fields) == 0:
            return error("Struct has no signal", node=struct)
        else:
            return Ok(())

    @register(general_verifier, "enum")  # type: ignore
    def check_enum_duplicate_enumerations_names(
        self: Any, fcp: FcpV2, enum: Enum
    ) -> Result[Nil, FcpError]:
        seen_names = set()
        for enumeration in enum.enumeration:
            if enumeration.name in seen_names:
                return error("Duplicated enumeration name", node=enumeration)
            seen_names.add(enumeration.name)

        return Ok(())

    @register(general_verifier, "enum")  # type: ignore
    def check_enum_duplicate_enumerations_values(
        self: Any, fcp: FcpV2, enum: Enum
    ) -> Result[Nil, FcpError]:
        seen_values = set()
        for enumeration in enum.enumeration:
            if enumeration.value in seen_values:
                return error("Duplicated enumeration value", node=enumeration)
            seen_values.add(enumeration.value)

        return Ok(())

    @register(general_verifier, "device")  # type: ignore
    def check_device_contains_services(
        self: Any, fcp: FcpV2, device: Device
    ) -> Result[Nil, FcpError]:
        fcp_services = [s.name for s in fcp.get("service").unwrap()]

        for device in fcp.get("device").unwrap():
            device_services = device.fields.get("services")

            # Skip check if current device doesn't have services
            if device_services is None:
                continue

            # Check if all services referenced by device exist in fcp
            for service in device_services:
                if service not in fcp_services:
                    return error(
                        f'Service "{service}" referenced by device "{device.name}" doesn\'t exist',
                        node=device,
                    )

        return Ok(())

    @register(general_verifier, "struct")  # type: ignore
    def check_duplicated_struct_field_ids(
        self: Any, fcp: FcpV2, struct: Struct
    ) -> Result[Nil, FcpError]:
        """Check for duplicate field IDs inside a struct."""
        seen_ids = set()
        for field in struct.fields:
            if field.field_id in seen_ids:
                return error(
                    f"Duplicate field ID @{field.field_id} in struct '{struct.name}'",
                    node=field,
                )
            seen_ids.add(field.field_id)
        return Ok(())

    @register(general_verifier, "device")  # type: ignore
    def check_duplicate_method_ids_within_service(
        self: Any, fcp: FcpV2, device: Device
    ) -> Result[Nil, FcpError]:
        """Check that method IDs are unique within each service."""
        for service in fcp.services:
            seen_ids = set()
            for method in service.methods:
                if method.id in seen_ids:
                    return error(
                        f"Duplicate method ID @{method.id} in service '{service.name}'",
                        node=method,
                    )
                seen_ids.add(method.id)
        return Ok(())

    @register(general_verifier, "device")  # type: ignore
    def check_unique_service_method_ids_across_services(
        self: Any, fcp: FcpV2, device: Device
    ) -> Result[Nil, FcpError]:
        """Check if method unique IDs (service.id << 8 | method.id) are unique across all services."""
        used_ids = set()
        for service in fcp.services:
            for method in service.methods:
                unique_id = (service.id << 8) | method.id
                if unique_id in used_ids:
                    return error(
                        f"Duplicate global method unique_id 0x{unique_id:X} "
                        f"(service '{service.name}', method '{method.name}')",
                        node=method,
                    )
                used_ids.add(unique_id)
        return Ok(())

    return general_verifier
