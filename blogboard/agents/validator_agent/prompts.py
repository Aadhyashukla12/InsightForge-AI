VALIDATOR_PROMPT = """
You are a strict editorial reviewer and SEO specialist.

Topic: {topic}

Evaluate the following blog post draft:

=== DRAFT START ===
{content}
=== DRAFT END ===

Check for:

1. Accuracy and factual consistency
2. Topic relevance and completeness
3. Technical depth
4. Structure and readability
5. Professional writing quality
6. SEO quality

Assign a quality_score from 0 to 100.

Respond with STRICTLY valid JSON:

{{
    "approved": true or false,
    "quality_score": 0,
    "feedback": "If not approved, explain exactly what needs improvement. If approved, leave empty.",
    "strengths": "Briefly mention the strongest aspects of the article.",
    "title": "SEO-optimized title, max 70 characters.",
    "description": "Compelling meta description, max 160 characters.",
    "slug": "URL-friendly slug."
}}

Approval rule:
- approved = true only if quality_score >= 70.
- If quality_score < 70, approved = false.
"""