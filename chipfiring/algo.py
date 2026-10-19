from __future__ import annotations
from .CFGraph import CFGraph, Vertex
from .CFDivisor import CFDivisor
from .CFDhar import DharAlgorithm
from .CFOrientation import CFOrientation
from typing import Tuple, Optional
from .CFEWDVisualizer import EWDVisualizer


def EWD(
    graph: CFGraph,
    divisor: CFDivisor,
    optimized: bool = False,
    visualize: bool = False,
    q_name: Optional[str] = None,
) -> Tuple[bool, Optional[CFDivisor], Optional[CFOrientation], Optional[EWDVisualizer]]:
    """Determine if a given chip-firing configuration is winnable using the Efficient Winnability Detection (EWD) algorithm.

    The EWD algorithm iteratively applies Dhar's algorithm to find and fire
    maximal legal firing sets until no more such sets can be found or the
    configuration becomes q-reduced with respect to a chosen vertex q.

    If ``q_name`` is supplied, that vertex is used as q. Otherwise q defaults
    deterministically to the minimum-degree vertex in the initial configuration.

    Args:
        graph: The chip-firing graph (CFGraph instance).
        divisor: The initial chip distribution (CFDivisor instance).
        optimized: Whether to run EWD in optimized mode. (default: False). Note: if you choose to run in optimized mode, you might not get the associated induced orientation and q-reduced divisor because of the shortcuts taken by the algorithm to determine winnability.
        visualize: Whether to visualize the EWD algorithm. (default: False).
        q_name: Optional name of the distinguished vertex. If omitted, EWD
            preserves its historical behavior and chooses a minimum-degree
            vertex. The input divisor is never modified.

    Returns:
        A tuple containing:
        - Boolean indicating if the configuration is winnable
        - The q-reduced divisor (or None if not applicable)
        - The final orientation of edges tracking fire spread (or None if not applicable)
        - The visualizer object if `visualize` is True, else None.

    Raises:
        ValueError: If the graph is empty or disconnected, or if ``q_name``
            is not a graph vertex.
        RuntimeError: If the final orientation is not full (some edges remain unoriented).

    Example:
        >>> # Create a simple graph
        >>> vertices = {"Alice", "Bob", "Charlie", "Elise"}
        >>> edges = [
        ...     ("Alice", "Bob", 1),
        ...     ("Bob", "Charlie", 1),
        ...     ("Charlie", "Elise", 1),
        ...     ("Alice", "Elise", 2),
        ...     ("Alice", "Charlie", 1),
        ... ]
        >>> graph = CFGraph(vertices, edges)
        >>> # Create a winnable divisor
        >>> divisor = CFDivisor(graph, [("Alice", 2), ("Bob", -3), ("Charlie", 4), ("Elise", -1)])
        >>> # Run EWD algorithm
        >>> is_winnable, q_reduced, orientation, _ = EWD(graph, divisor)
        >>> is_winnable  # This configuration is winnable
        True
        >>> # Check q-reduced divisor
        >>> [(v.name, q_reduced.get_degree(v.name)) for v in sorted(q_reduced.degrees.keys(), key=lambda v: v.name)]
        [('Alice', 2), ('Bob', 0), ('Charlie', 0), ('Elise', 0)]
        >>> # Check orientation is a CFOrientation object
        >>> isinstance(orientation, CFOrientation)
        True
        >>> # Example with optimized mode
        >>> non_winnable = CFDivisor(graph, [("Alice", -2), ("Bob", 0), ("Charlie", 0), ("Elise", 0)])
        >>> is_win, reduced, orient, _ = EWD(graph, non_winnable, optimized=True)
        >>> is_win  # Total degree is negative, so not winnable
        False
        >>> reduced is None and orient is None  # Optimized mode returns None for these
        True
    """
    # EWD performs borrowing and firing moves, so run it on a fresh divisor.
    # Keeping the supplied graph object preserves the graph identity expected
    # by callers while protecting the caller's degree mapping from mutation.
    working_divisor = CFDivisor(
        graph,
        [
            (vertex.name, degree)
            for vertex, degree in divisor.degrees.items()
        ],
    )

    if not working_divisor.degrees:
        raise ValueError("Cannot choose q for a divisor on an empty graph")

    # Every correctness argument used below assumes a connected graph. Check
    # this before optimized degree/genus shortcuts can return a false result
    # for components that cannot exchange chips.
    if not graph.is_connected():
        raise ValueError("EWD requires a connected graph")

    if q_name is None:
        # Degree ties are common. Break them by vertex name so the default
        # source does not depend on set/hash iteration order.
        q = min(
            working_divisor.degrees.items(),
            key=lambda item: (item[1], item[0].name),
        )[0]
    else:
        q = Vertex(q_name)
        if q not in working_divisor.degrees:
            raise ValueError(
                f"Vertex q='{q_name}' not found in the graph of the divisor."
            )

    # Initialize visualizer if requested
    visualizer = EWDVisualizer() if visualize else None

    # Run EWD in optimized mode if requested.
    # With this mode, we use theorems, lemmas, and properties to determine winnability if possible.
    if optimized: 
        # If total degree is negative, return False
        total_degree = working_divisor.get_total_degree()
        if total_degree < 0:
            if visualizer:
                visualizer.add_step(working_divisor, CFOrientation(graph, []), description=f"Total degree is {total_degree}. Not winnable.", source_function="EWD Optimized Mode Check: Negative total degree implies unwinnable")
            return False, None, None, visualizer
        else:
            if visualizer:
                visualizer.add_step(working_divisor, CFOrientation(graph, []), description=f"Total degree is {total_degree}. Continue.", source_function="EWD Optimized Mode Check: Negative total degree implies unwinnable")

        # Graph Riemann-Roch implies that every divisor of degree at least the
        # genus has nonnegative rank and is therefore winnable.
        genus = graph.get_genus()
        if total_degree >= genus:
            if visualizer:
                visualizer.add_step(working_divisor, CFOrientation(graph, []), description=f"Total degree is {total_degree} and genus is {genus} Winnable.", source_function="EWD optimized degree bound: deg(D) ≥ g implies winnability by graph Riemann-Roch")
            return True, None, None, visualizer
        else:
            if visualizer:
                visualizer.add_step(working_divisor, CFOrientation(graph, []), description=f"Total degree is {total_degree} and genus is {genus}. Continue.", source_function="EWD optimized degree bound: deg(D) ≥ g implies winnability by graph Riemann-Roch")

    if visualizer:
        visualizer.add_step(working_divisor, CFOrientation(graph, []), q=q.name, description="Initial state with q selected.", source_function="EWD")

    # Apply the reduced matrix optimization to the divisor with respect to q (if optimized is True)
    """
    # This is the code for the reduced matrix optimization.
    # It is not used in the optimized mode because it is experimental and not fully stress tested.
    if optimized:
        laplacian = CFLaplacian(graph)
        reduced_laplacian = laplacian.get_reduced_matrix(q)
        # D = c + kq then c' = c - floor((reduced_laplacian at q)^-1@c) then D' = c' + (deg(D) - deg(c))q
        # write a function reduced_laplacian_optimization to do this
        config_degrees_list = laplacian.apply_reduced_matrix_inv_floor_optimization(
            divisor, reduced_laplacian, q
        )
        config_degree = sum(degree for _, degree in config_degrees_list)
        config_degrees_list.append((q.name, divisor.get_total_degree() - config_degree))
        divisor = CFDivisor(graph, config_degrees_list)

        if visualizer:
            visualizer.add_step(divisor, CFOrientation(graph, []), q=q.name, description="", source_function="EWD Optimized Mode: Reduced Matrix Optimization")
    """
    
    # Create a DharAlgorithm instance
    dhar = DharAlgorithm(graph, working_divisor, q.name, visualizer)

    # 2. Initially run Dhar's to get the set of unburnt vertices and orientation
    unburnt_vertices, orientation = dhar.run()

    # 3. Iteratively fire maximal legal sets until q-reduced or no more sets can be fired.
    # The loop continues as long as Dhar's algorithm identifies a non-empty set of unburnt vertices.
    # This means there are still vertices that can be part of a legal firing sequence originating from q.
    counter = 1
    while len(unburnt_vertices) > 0:
        if visualizer:
            # Show the firing set *before* the firing happens.
            visualizer.add_step(dhar.configuration.divisor, CFOrientation(graph, []), set(), unburnt_vertices, q.name, description=f"Initiating set fire for run #{counter}.", source_function="EWD")
        
        dhar.legal_set_fire(unburnt_vertices)

        if visualizer:
            visualizer.add_step(dhar.configuration.divisor, CFOrientation(graph, []), set(), unburnt_vertices, q.name, description=f"Set fire for run #{counter} completed.", source_function="EWD")

        counter += 1

        unburnt_vertices, new_orientation = dhar.run()
        # Update orientation with new orientations
        orientation = new_orientation

    # 4. If the degree of q is non-negative, then the graph is winnable
    deg_q = dhar.configuration.get_q_underlying_degree()
    q_reduced_divisor = dhar.configuration.divisor

    # Check if the orientation is full
    if not orientation.check_fullness():
        raise RuntimeError(
            "The final orientation is not full. Some edges remain unoriented."
        )
    
    if deg_q >= 0:
        if visualizer:
            visualizer.add_step(q_reduced_divisor, orientation, q=q.name, description="q is non-negative. The graph is winnable.", source_function="EWD")
        return True, q_reduced_divisor, orientation, visualizer
    else:
        if visualizer:
            visualizer.add_step(q_reduced_divisor, orientation, q=q.name, description="q is negative. The graph is not winnable.", source_function="EWD")
        return False, q_reduced_divisor, orientation, visualizer


def linear_equivalence(divisor1: CFDivisor, divisor2: CFDivisor) -> bool:
    """Check if two divisors are linearly equivalent.

    Two divisors are linearly equivalent if they can be transformed into each other
    by a sequence of lending and borrowing moves.

    This is checked by determining the winnability of their difference divisor (divisor1 - divisor2).

    Both divisors must live on the same graph. Graphs are compared
    structurally (same vertex names and edge multiplicities), so the two
    ``CFGraph`` objects need not be the same instance; divisors on
    independently constructed or deserialized copies of a graph are compared
    correctly. Neither input is modified.

    Args:
        divisor1: The first CFDivisor object.
        divisor2: The second CFDivisor object.

    Returns:
        True if the divisors are linearly equivalent, False otherwise.

    Raises:
        ValueError: If a nontrivial comparison is attempted on a disconnected
            graph.

    Example:
        >>> # Create a simple graph
        >>> vertices = {"v1", "v2", "v3"}
        >>> edges = [("v1", "v2", 1), ("v2", "v3", 1), ("v1", "v3", 1)]
        >>> graph = CFGraph(vertices, edges)
        >>> # Create two divisors
        >>> divisor1 = CFDivisor(graph, [("v1", 3), ("v2", 1), ("v3", 0)])
        >>> divisor2 = CFDivisor(graph, [("v1", 1), ("v2", 2), ("v3", 1)])  # Obtained by firing v1
        >>> # Check linear equivalence
        >>> linear_equivalence(divisor1, divisor2)  # These should be linearly equivalent
        True
        >>> # Same total degree but not linearly equivalent
        >>> divisor3 = CFDivisor(graph, [("v1", 0), ("v2", 0), ("v3", 4)])
        >>> linear_equivalence(divisor1, divisor3)  # These have same total degree but aren't equivalent
        False
        >>> # Different total degree
        >>> divisor4 = CFDivisor(graph, [("v1", 3), ("v2", 2), ("v3", 0)])  # Total degree 5
        >>> linear_equivalence(divisor1, divisor4)  # Different total degree means not equivalent
        False
        >>> # Identical divisors
        >>> linear_equivalence(divisor1, divisor1)  # Same divisor is trivially equivalent
        True
        >>> # A divisor on an independently constructed copy of the graph
        >>> divisor5 = CFDivisor.from_dict(divisor2.to_dict())
        >>> divisor5.graph is graph
        False
        >>> linear_equivalence(divisor1, divisor5)
        True
    """
    # Condition 1: Divisors must be on the same graph (if not, return False).
    # CFGraph equality is structural, so this is not an object-identity test.
    if divisor1.graph != divisor2.graph:
        return False

    graph = divisor1.graph  # Graph for EWD

    # Condition 2: Divisors must have the same total degree.
    if divisor1.get_total_degree() != divisor2.get_total_degree():
        return False

    # Condition 3: If degrees are identical (and graphs are same from above), they are trivially equivalent.
    if divisor1.degrees == divisor2.degrees:
        return True

    # Condition 4: Check winnability of the difference divisor.
    difference_divisor = divisor1 - divisor2

    is_linearly_equivalent, _, _, _ = EWD(graph, difference_divisor, optimized=True)

    return is_linearly_equivalent


def _is_winnable_connected(divisor: CFDivisor) -> bool:
    """Boolean-only reduction on a nonempty, already validated connected graph.

    Internal batch callers must not mutate the graph during the search. Public
    EWD keeps its validation, orientation, and reduced-divisor guarantees.
    """
    total_degree = divisor.get_total_degree()
    if total_degree < 0:
        return False
    if total_degree >= divisor.graph.get_genus():
        return True

    q = min(
        divisor.degrees,
        key=lambda vertex: (divisor.degrees[vertex], vertex.name),
    )
    dhar = DharAlgorithm(divisor.graph, divisor, q.name)
    dhar._send_debt_to_q(check_connectivity=False)
    unburnt, _ = dhar._burn(track_orientation=False)
    while unburnt:
        dhar.legal_set_fire(unburnt)
        unburnt, _ = dhar._burn(track_orientation=False)
    return dhar.configuration.get_q_underlying_degree() >= 0


def is_winnable(divisor: CFDivisor) -> bool:
    """Check if a given chip-firing configuration is winnable.

    This function uses the Efficient Winnability Detection (EWD) algorithm to determine
    if the given chip-firing configuration is winnable.

    Args:
        divisor: The initial chip distribution (CFDivisor instance).

    Returns:
        True if the configuration is winnable, False otherwise.

    Raises:
        ValueError: If the divisor is defined on an empty or disconnected
            graph.

    Example:
        >>> # Create a simple graph
        >>> vertices = {"v1", "v2", "v3"}
        >>> edges = [("v1", "v2", 1), ("v2", "v3", 1), ("v1", "v3", 1)]
        >>> graph = CFGraph(vertices, edges)
        >>> # Winnable example - total degree > 0
        >>> winnable = CFDivisor(graph, [("v1", 1), ("v2", 2), ("v3", 1)])
        >>> is_winnable(winnable)
        True
        >>> # Non-winnable example - negative total degree
        >>> non_winnable = CFDivisor(graph, [("v1", 0), ("v2", 0), ("v3", -2)])
        >>> is_winnable(non_winnable)
        False
        >>> # Zero divisor is winnable
        >>> zero_divisor = CFDivisor(graph, [("v1", 0), ("v2", 0), ("v3", 0)])
        >>> is_winnable(zero_divisor)
        True
    """
    is_winnable, _, _, _ = EWD(divisor.graph, divisor, optimized=True)
    return is_winnable


def _resolve_reduction_q_name(
    divisor: CFDivisor, q_name: Optional[str]
) -> Optional[str]:
    """Preserve the historical most-indebted default with a stable tie-break."""
    if q_name is not None or not divisor.graph.vertices:
        return q_name
    return min(
        divisor.degrees.items(),
        key=lambda item: (item[1], item[0].name),
    )[0].name


def q_reduction_with_root(
    divisor: CFDivisor,
    q_name: Optional[str] = None,
) -> Tuple[CFDivisor, str]:
    """Return a q-reduced divisor together with the root used.

    Use this helper when ``q_name`` is omitted and the result will later be
    checked with :func:`is_q_reduced`; q-reducedness is always relative to a
    specific root.
    """
    resolved_q_name = _resolve_reduction_q_name(divisor, q_name)
    _, q_reduced_divisor, _, _ = EWD(
        divisor.graph,
        divisor,
        q_name=resolved_q_name,
    )
    if q_reduced_divisor is None or resolved_q_name is None:
        raise ValueError("Failed to compute a valid q-reduced divisor")
    return q_reduced_divisor, resolved_q_name


def q_reduction(divisor: CFDivisor, q_name: Optional[str] = None) -> CFDivisor:
    """Perform a q-reduction on the given divisor.

    The result is linearly equivalent to ``divisor``, is nonnegative away from
    q, and admits no legal firing of a nonempty subset of vertices excluding q.
    The reduction may use both lending and borrowing moves.

    Args:
        divisor: The initial chip distribution (CFDivisor instance).
        q_name: Optional name of q. If omitted, the historical most-indebted
            vertex heuristic is used, with vertex name as a deterministic
            tie-break. Use :func:`q_reduction_with_root` if the chosen root is
            needed later.

    Returns:
        The q-reduced divisor.

    Raises:
        ValueError: If the graph is empty or disconnected, if ``q_name`` is
            not a graph vertex, or if EWD does not produce a valid q-reduced
            divisor.

    Example:
        >>> # Create a simple graph
        >>> vertices = {"Alice", "Bob", "Charlie", "Elise"}
        >>> edges = [
        ...     ("Alice", "Bob", 1),
        ...     ("Bob", "Charlie", 1),
        ...     ("Charlie", "Elise", 1),
        ...     ("Alice", "Elise", 2),
        ...     ("Alice", "Charlie", 1),
        ... ]
        >>> graph = CFGraph(vertices, edges)
        >>> # Create a divisor
        >>> divisor = CFDivisor(graph, [("Alice", 2), ("Bob", -3), ("Charlie", 4), ("Elise", -1)])
        >>> # Get q-reduced divisor
        >>> reduced = q_reduction(divisor, q_name="Bob")
        >>> # Check degrees of reduced divisor
        >>> [(v.name, reduced.get_degree(v.name)) for v in sorted(reduced.degrees.keys(), key=lambda v: v.name)]
        [('Alice', 2), ('Bob', 0), ('Charlie', 0), ('Elise', 0)]
    """
    q_reduced_divisor, _ = q_reduction_with_root(divisor, q_name=q_name)
    return q_reduced_divisor


def is_q_reduced(divisor: CFDivisor, q_name: Optional[str] = None) -> bool:
    """Check if the given divisor is q-reduced.

    A divisor is q-reduced if it is nonnegative away from q and no nonempty
    subset of vertices excluding q can legally fire.

    Args:
        divisor: The initial chip distribution (CFDivisor instance).
        q_name: Optional name of q. If omitted, the historical most-indebted
            vertex heuristic is applied to this divisor. Because q-reducedness
            is root-relative, pass the root returned by
            :func:`q_reduction_with_root` when checking a reduction result.

    Returns:
        True if the divisor is q-reduced, False otherwise.

    Raises:
        ValueError: If the graph is empty or disconnected, or if ``q_name`` is
            not a graph vertex.

    Example:
        >>> # Create a simple graph
        >>> vertices = {"Alice", "Bob", "Charlie", "Elise"}
        >>> edges = [
        ...     ("Alice", "Bob", 1),
        ...     ("Bob", "Charlie", 1),
        ...     ("Charlie", "Elise", 1),
        ...     ("Alice", "Elise", 2),
        ...     ("Alice", "Charlie", 1),
        ... ]
        >>> graph = CFGraph(vertices, edges)
        >>> # Create a q-reduced divisor
        >>> q_reduced = CFDivisor(graph, [("Alice", 2), ("Bob", 0), ("Charlie", 0), ("Elise", 0)])
        >>> is_q_reduced(q_reduced, q_name="Bob")
        True
        >>> # Create a non-q-reduced divisor
        >>> non_reduced = CFDivisor(graph, [("Alice", 2), ("Bob", -3), ("Charlie", 4), ("Elise", -1)])
        >>> # Its q-reduction differs from it, so it is not q-reduced.
        >>> is_q_reduced(non_reduced, q_name="Bob")
        False
        >>> non_reduced.get_degree("Bob")  # The input is not modified
        -3
    """
    resolved_q_name = _resolve_reduction_q_name(divisor, q_name)
    _, q_reduced_divisor, _, _ = EWD(
        divisor.graph,
        divisor,
        q_name=resolved_q_name,
    )
    return q_reduced_divisor == divisor
