"""Will the part survive having its supports removed, and where does it break first?

Start at :func:`bambu_studio_ai.strength.analysis.analyse`. The modules, in the order it
uses them: ``toolpaths`` (the supports in the G-code), ``grid``, ``element``,
``preconditioner`` and ``solver`` (finite elements), ``contacts``, ``removal`` and ``push``
(the loads), ``material`` (what the filament takes) and ``risk_map`` (the 3D page).
"""
