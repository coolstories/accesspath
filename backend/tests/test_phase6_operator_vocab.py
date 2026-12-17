"""Phase 6: what the AI operator perceives and can do beyond named controls: a field's stated format (placeholder,
hint, pattern) and drops at a position (a pin onto an unlabelled map)."""

from __future__ import annotations

import pytest

from accesspath.agents.base import drop_point
from accesspath.explore.operator import SYSTEM, Operator
from accesspath.models import ElementDescriptor


def _field(**kw) -> ElementDescriptor:
    return ElementDescriptor.model_validate({"fp": "f", "tag": "input", "type": "text", "interactive": True, "editable": True, **kw})


def test_the_operator_sees_a_fields_placeholder_and_hint() -> None:
    line = Operator.render_controls([_field(name="Date of birth", placeholder="DD/MM/YYYY", description="For example, 27/03/1990")])
    assert 'placeholder="DD/MM/YYYY"' in line and 'hint="For example, 27/03/1990"' in line
    # A placeholder that is the field's only name is not repeated.
    assert "placeholder=" not in Operator.render_controls([_field(placeholder="Search")])
    assert 'hint="pattern [A-Z]{2}-[0-9]{4}"' in Operator.render_controls([_field(name="Reference", description="pattern [A-Z]{2}-[0-9]{4}")])
    assert "placeholder or hint" in SYSTEM


@pytest.mark.parametrize("value,expected", [("Map @ 0.250,0.750", ("Map", 0.25, 0.75)), ("Map @ 0,1", ("Map", 0.0, 1.0)),
                                            ("Map", ("Map", None, None)), ("Map @ 2,1", ("Map @ 2,1", None, None))])
def test_drop_positions_are_fractions_inside_the_destination(value, expected) -> None:
    assert drop_point(value) == expected


def test_the_operator_is_told_it_can_drop_at_a_screen_position() -> None:
    assert '"x" and "y" WITHOUT "to"' in SYSTEM


# ---- information outcomes: a lookup whose result shows what the person typed ------------------------------------

def _reh(**kw):
    from accesspath.explore.operator import Rehearsal
    from accesspath.models import TaskStep

    r = Rehearsal()
    r.full_steps = [TaskStep(action="fill", target="Tracking number", value="PW12345678"), TaskStep(action="activate", target="Find")]
    for k, v in kw.items():
        setattr(r, k, v)
    return r


def test_an_information_outcome_completes_only_when_no_attempt_submitted() -> None:
    from accesspath.explore.pipeline import ExplorationPipeline

    first = _reh(reason="stalled", info_line="")
    second = _reh(reason="stalled", info_line="Parcel PW12345678: arriving tomorrow", continuation=["Change delivery"])
    got = ExplorationPipeline._information_outcome(second, first)
    assert got.completed and got.reason.startswith("completed: information") and len(got.steps) == 2
    done = _reh(completed=True, reason="completed: the verifier observed the submission", info_line="x")
    assert ExplorationPipeline._information_outcome(done, first) is done and done.reason.endswith("submission")
    neither = _reh(reason="stalled")
    assert not ExplorationPipeline._information_outcome(neither, _reh(reason="stalled")).completed


def test_a_lookup_task_is_verified_by_its_result_text() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow

    wf = DiscoveredWorkflow(id="w", name="Track", goal="g", state="S1", start_url="http://x/track", steps=[],
                            completion_text="Parcel PW12345678: arriving tomorrow")
    c = wf.completion()
    assert c.text_present == "Parcel PW12345678: arriving tomorrow" and not c.submission
