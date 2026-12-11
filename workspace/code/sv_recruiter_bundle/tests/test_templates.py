"""
Tests for sv_recruiter_bundle templates
"""

import sys
import os
import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../templates/python')))

from template_01_connection_request_personalizer import generate_connection_note
from template_02_inmail_value_pitch import generate_inmail_pitch
from template_03_followup_social_proof import generate_followup
from template_04_interview_scheduling_sequence import generate_scheduling_message
from template_05_pipeline_analytics_logger import PipelineTracker

def test_connection_note_length():
    data = {"name": "Sarah", "company": "NexusAI", "recent_milestone": "Series A", "tech_stack": "Distributed Systems"}
    note = generate_connection_note(data)
    assert len(note) <= 300
    assert "Sarah" in note

def test_inmail_pitch():
    data = {"recruiter_name": "Alex", "company": "VelocePay", "role": "Staff Backend", "candidate_summary": "Ex-Stripe"}
    res = generate_inmail_pitch(data)
    assert "subject" in res
    assert "body" in res
    assert "Alex" in res["body"]

def test_followup():
    msg = generate_followup({"name": "Jessica", "company": "CloudScale", "similar_company": "fintech"})
    assert "Jessica" in msg
    assert "CloudScale" in msg

def test_scheduling():
    msg = generate_scheduling_message({"name": "David", "company": "DataFlow", "cal_link": "https://cal.com/test"})
    assert "https://cal.com/test" in msg

def test_pipeline_tracker(tmp_path):
    d = tmp_path / "sub"
    d.mkdir()
    f = d / "metrics.json"
    tracker = PipelineTracker(str(f))
    tracker.log_event("sent", "TestRecruiter", "TestCo")
    assert tracker.data["sent"] == 1
