"""PROMPTS are the "source code" of an agent: they define its job, rules and output format.

We use string.Template ($name placeholders) instead of str.format because our prompts
contain JSON, and JSON uses { } which str.format would try to interpret.
"""

# GIVEN. The Scout is a RECALL agent: find plausible jobs fast and cheaply.
# Placeholders: $profile  $keywords  $feedback  $max_candidates
SCOUT_TASK = """You are the SCOUT in a two-agent job-hunting team. A second agent, the
JUDGE, will review everything you shortlist.

CANDIDATE PROFILE
$profile

FEEDBACK FROM THE JUDGE (from the previous round)
$feedback

YOUR JOB
1. Pick up to 3 search keywords. Start from these defaults: $keywords.
   If the JUDGE gave feedback, CHANGE your keywords to follow it.
2. Call the search_jobs tool once per keyword.
3. From the cards returned, shortlist at most $max_candidates jobs that look plausible
   from the title and tags. Only use ids that search_jobs returned. Never invent ids.
4. Finish by calling final_answer with JSON exactly like this:
   {"shortlist": ["remotive:123", "remotive:456"], "notes": "one short sentence"}
"""

# TODO(4): write the JUDGE's prompt. The Judge is a PRECISION agent: strict, honest.
#
# Your template may use these placeholders (written with a dollar sign):
#   $profile     the candidate profile text
#   $candidates  the shortlist, one job per block (id, title, company, tags, snippet)
#   $threshold   the minimum score that triggers an alert
#
# It must tell the Judge to:
#   - score EVERY candidate from 1 to 10 for fit (say what 9-10 and 1-3 mean, and that
#     seniority such as "4+ years" or a field mismatch should lower the score a lot)
#   - use the get_job_details tool only when title/tags/snippet are not enough
#   - only use job_ids from the candidate list
#   - finish with final_answer containing JSON in EXACTLY this shape:
#       {"verdicts": [{"job_id": "...", "score": 8, "reason": "one sentence"}],
#        "feedback": "one sentence telling the Scout what to search next, or empty"}
#
# Tip: look at SCOUT_TASK above to see the style. Be specific: vague prompts give vague
# agents. Check yourself:  pytest tests/test_pipeline.py::test_judge_prompt_contract
JUDGE_TASK = ""
