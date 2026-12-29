======
Syntax
======

Built-in types
==============

In a struct field, write the type after the colon. For example,
``sequence @0: u16`` declares field number 0 as a 16-bit unsigned integer.

* **Integers** use ``u`` for unsigned values and ``i`` for signed values.
  The number gives the width in bits, from 1 to 64. For example, ``u3``
  holds values from 0 to 7, and ``i8`` represents a signed 8-bit value.
* **Floating-point numbers** use ``f32`` for single precision or ``f64``
  for double precision.
* **Strings** use ``str``.

To store exactly three readings, use a fixed-length array such as
``[i16, 3]``. Omit the length for a dynamic array such as ``[i16]``.
Wrap a type in ``Optional[...]`` when a value may be absent. For example,
an optional label can be absent even when an empty string is a valid label.

.. code-block:: fcp

   version: "3"

   struct Sample {
       sequence @0: u16,
       readings @1: [i16, 3],
       history @2: [i16],
       label @3: Optional[str],
       scale @4: f32,
   }

Check the supported features table in the project README before choosing
types for a particular plugin. For example, the C plugin supports integers
and floating-point numbers but does not support strings.

Use expressions
===============

Use expressions can be used to import definitions from other files.

.. code-block:: fcp

   use example_file::ExampleDefinition;
