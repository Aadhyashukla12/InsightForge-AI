import json
import re
from datetime import datetime

from blogboard.graph.state import BlogState
from blogboard.services.llm import LLMAgentService
from blogboard.services.storage import R2StorageService
from blogboard.services.prompt_manager import prompt_manager
from .prompts import VALIDATOR_PROMPT


def validator_node(state: BlogState) -> BlogState:
    print("  => [ValidatorAgent] Running...")

    # Dry run
    if state.get("dry_run"):
        print("  [DRY RUN] Simulating Approval and Metadata Gen.")

        return {
            **state,
            "revision_needed": False,
            "title": "Dry Run Generated Title",
            "slug": "dry-run-generated",
            "md_path": "storage://dry-run",
            "description": "Dry run generic description.",
            "quality_score": 85,
            "strengths": "Dry run validation completed successfully."
        }

    current_revision = state.get("revision_count", 0)
    topic = state.get("topic")
    content = state.get("content", "")
    domain = state.get("domain")
    date = state.get(
        "date",
        datetime.now().strftime("%Y-%m-%d")
    )

    # Build validator prompt
    prompt = prompt_manager.get_prompt(
        prompt_name="Validator_Prompt",
        fallback_prompt=VALIDATOR_PROMPT,
        topic=topic,
        content=content
    )

    # Run LLM validator
    llm_service = LLMAgentService(temperature=0.1)
    res = llm_service.llm.invoke(prompt)

    raw = res.content.strip()

    # Remove markdown JSON fences if returned by the LLM
    raw = re.sub(
        r"^```json\s*",
        "",
        raw,
        flags=re.MULTILINE
    )

    raw = re.sub(
        r"```\s*$",
        "",
        raw,
        flags=re.MULTILINE
    )

    try:
        data = json.loads(raw.strip())

        quality_score = int(
            data.get("quality_score", 0)
        )

        # Keep score within valid range
        quality_score = max(
            0,
            min(100, quality_score)
        )

        strengths = data.get(
            "strengths",
            ""
        )

        approved = data.get(
            "approved",
            quality_score >= 70
        )

        # Enforce our quality threshold
        if quality_score < 70:
            approved = False

        feedback = data.get(
            "feedback",
            ""
        )

        title = data.get(
            "title",
            topic
        )

        description = data.get(
            "description",
            "A blog post about " + (topic or "")
        )

        slug_value = data.get(
            "slug",
            (title or "article")
            .lower()
            .replace(" ", "-")
        )

    except (json.JSONDecodeError, ValueError, TypeError):
        print(
            "  [WARN] Validator failed to return "
            "valid JSON. Using fallback."
        )

        quality_score = 70
        strengths = ""
        approved = True
        feedback = ""

        title = (
            topic[:70]
            if topic
            else "Generated Article"
        )

        description = (
            "A blog post about " + title
        )

        slug_value = (
            title
            .lower()
            .replace(" ", "-")
        )

    # Maximum revision protection
    if not approved and current_revision >= 3:
        print(
            "  [WARN] Max revisions reached. "
            "Forcing approval."
        )
        approved = True

    revision_needed = not approved

    # Rejected article
    if revision_needed:
        print(
            f"  [AGENT] Draft REJECTED. "
            f"Quality Score: {quality_score}/100"
        )

        print(
            f"  [AGENT] Feedback: {feedback}"
        )

        return {
            **state,
            "revision_needed": True,
            "validator_feedback": feedback,
            "revision_count": current_revision + 1,
            "quality_score": quality_score,
            "strengths": strengths
        }

    # Approved article
    print(
        f"  [AGENT] Draft APPROVED! "
        f"Quality Score: {quality_score}/100"
    )

    if strengths:
        print(
            f"  [AGENT] Strengths: {strengths}"
        )

    # Clean slug
    slug_value = re.sub(
        r"[^\w\s-]",
        "",
        slug_value
    ).strip("-")

    slug_value = re.sub(
        r"\s+",
        "-",
        slug_value
    ).lower()

    md_relative = (
        f"blogs/{domain}/{slug_value}.md"
    )

    # Save article
    storage = R2StorageService()

    storage.put_object(
        md_relative,
        content,
        content_type="text/markdown"
    )

    # Update article registry
    articles = storage.get_articles_json(
        domain
    )

    articles = [
        article
        for article in articles
        if article.get("id") != md_relative
    ]

    articles.append({
        "id": md_relative,
        "category": domain,
        "topic": topic,
        "subtopics": state.get(
            "subtopics",
            ""
        ),
        "title": title,
        "description": description,
        "date": date,
        "tags": [domain],
        "readTime": state.get(
            "read_time",
            "5 min"
        ),
        "qualityScore": quality_score,
        "strengths": strengths,
        "file": md_relative
    })

    articles = sorted(
        articles,
        key=lambda x: x["date"],
        reverse=True
    )

    storage.save_articles_json(
        domain,
        articles
    )

    return {
        **state,
        "revision_needed": False,
        "title": title,
        "description": description,
        "slug": slug_value,
        "quality_score": quality_score,
        "strengths": strengths,
        "md_path": f"storage://{md_relative}"
    }