"""The shared assembly engine: ``matching.py`` holds the matching kernel (which entity fills which part, the one
acceptance rule), the device scans and the picker's options; ``inventory.py`` holds the thin Home Assistant reads of a
device; ``registry.py`` lists the types the Add flow offers (the only engine file that names one); ``flow.py`` holds the
Add flow's steps (``AddSteps``: the draft, page 1, one shell per page slot, the device menu, Save) and ``pages.py``
their look (field helpers, page 1, the device picture), both type-blind: each type's ``types/<id>/`` package draws and
encodes its own pages.

``matching.py`` and ``registry.py`` are pure: nothing in them imports Home Assistant or HAP-python. ``inventory.py``
reads the registries; ``flow.py`` and ``pages.py`` import voluptuous and Home Assistant's selectors. Import a submodule
by its dotted path only (``from .pages import x``), never ``from . import pages``: that form reads the package
attribute first, which a flow test can leave stale.
"""
