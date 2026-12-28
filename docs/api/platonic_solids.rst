Platonic Solids Module
=======================

Graph generators and gonality helpers for the five Platonic solids, used as
standard test cases for gonality bounds and scramble/bramble constructions.

Every Platonic solid graph is the 1-skeleton of a convex polyhedron, so each
one admits a clean wireframe drawing. These were generated from this
module's own ``tetrahedron()``, ``cube()``, ``octahedron()``,
``dodecahedron()``, and ``icosahedron()`` with
``examples/platonic_solids_figures.py``:

.. image:: ../_static/platonic_solids/tetrahedron.png
   :width: 32%
.. image:: ../_static/platonic_solids/cube.png
   :width: 32%
.. image:: ../_static/platonic_solids/octahedron.png
   :width: 32%

.. image:: ../_static/platonic_solids/dodecahedron.png
   :width: 32%
.. image:: ../_static/platonic_solids/icosahedron.png
   :width: 32%

.. automodule:: chipfiring.CFPlatonicSolids
   :members:
   :undoc-members:
   :show-inheritance:
   :special-members: __init__
   :exclude-members: __weakref__
