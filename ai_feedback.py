#!/usr/bin/env python3
"""AI feedback for the conversation simulator via OpenRouter.

Reads the API key from OPENROUTER_API_KEY (server-side) or accepts one from the
request when the server has no key configured. The model defaults to the current
DeepSeek flash model and can be overridden with OPENROUTER_MODEL.
"""

import json
import os
import re
import urllib.error
import urllib.request

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash-1214"


class FeedbackError(Exception):
    """Error with a safe, user-facing code (never includes secrets)."""

    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code = code
        self.detail = detail


def _clean_transcript(transcript):
    if not isinstance(transcript, list):
        return []
    cleaned = []
    for item in transcript[:30]:
        if not isinstance(item, dict):
            continue
        cleaned.append(
            {
                "question": str(item.get("question", ""))[:500],
                "expected": str(item.get("expected", ""))[:500],
                "answer": str(item.get("answer", ""))[:500],
                "skipped": bool(item.get("skipped", False)),
                "open": bool(item.get("open", False)),
            }
        )
    return cleaned


def build_messages(transcript, scenario=None):
    scenario = scenario if isinstance(scenario, dict) else {}
    chapter = str(scenario.get("chapter", ""))[:40]
    title = str(scenario.get("title", ""))[:200]

    system = (
        "आप एक अनुभवी हिंदी शिक्षक हैं जो शुरुआती विद्यार्थियों को बातचीत का अभ्यास कराते हैं।\n"
        "विद्यार्थी की बातचीत का मूल्यांकन कीजिए और सुधार के सुझाव दीजिए।\n\n"
        "नियम:\n"
        "- उत्तर केवल एक मान्य JSON ऑब्जेक्ट में दीजिए; कोई markdown या कोड फ़ेंस नहीं।\n"
        "- सभी फ़ीडबैक सरल हिंदी (देवनागरी) में दीजिए। अंग्रेज़ी वाक्य या अनुवाद न लिखें।\n"
        "- विद्यार्थी ने हिंग्लिश (रोमन) में लिखा हो तो उसे समझें; सुझाव में देवनागरी रूप दीजिए।\n"
        "- score 0 से 100 के बीच पूर्णांक दीजिए: भाषा की शुद्धता, प्रश्न के अनुसार जवाब और "
        "स्वाभाविक हिंदी के आधार पर।\n"
        "- खुले प्रश्नों (जैसे नाम, शहर, उम्र, मेजर) में जवाब का विषय सही होना चाहिए; "
        "वहाँ भी हिंदी की शुद्धता और वाक्य-रचना पर सुझाव दीजिए।\n"
        "- suggestions में केवल उन जवाबों के सुझाव दीजिए जिनमें सुधार ज़रूरी हो या जो छूट गए हों। "
        "हर सुझाव में question, your_answer, better, why दीजिए।\n"
        "- why छोटा और सरल हिंदी में हो।\n"
        "- यदि सब अच्छा है तो suggestions खाली रख सकते हैं और summary में प्रशंसा कीजिए।\n\n"
        "JSON का ढाँचा:\n"
        '{"score": 0, "summary": "...", "suggestions": '
        '[{"question": "...", "your_answer": "...", "better": "...", "why": "..."}]}'
    )

    lines = []
    if chapter or title:
        lines.append(f"अध्याय: {chapter}")
        lines.append(f"परिदृश्य: {title}")
    lines.append(f"कुल प्रश्न: {len(transcript)}")
    lines.append("विद्यार्थी की बातचीत:")
    for i, turn in enumerate(transcript, 1):
        lines.append(f"{i}. प्रश्न: {turn['question']}")
        if turn.get("expected"):
            lines.append(f"   सुझाया गया उत्तर: {turn['expected']}")
        if turn.get("skipped"):
            lines.append("   विद्यार्थी का जवाब: (छोड़ दिया)")
        else:
            answer = turn.get("answer", "") or "(खाली)"
            lines.append(f"   विद्यार्थी का जवाब: {answer}")
    user = "\n".join(lines)
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def parse_feedback(content):
    """Parse the model's JSON reply into a safe, normalized shape."""
    text = (content or "").strip()
    if not text:
        return {"score": None, "summary": "", "suggestions": []}

    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    data = None
    try:
        data = json.loads(cleaned)
    except Exception:
        match = re.search(r"\{.*\}", cleaned, re.S)
        if match:
            try:
                data = json.loads(match.group(0))
            except Exception:
                data = None

    if not isinstance(data, dict):
        return {"score": None, "summary": cleaned, "suggestions": []}

    score = data.get("score")
    try:
        score = int(round(float(score)))
        score = max(0, min(100, score))
    except (TypeError, ValueError):
        score = None

    summary = data.get("summary")
    summary = str(summary).strip() if summary is not None else ""

    suggestions = []
    raw = data.get("suggestions")
    if isinstance(raw, list):
        for item in raw[:8]:
            if isinstance(item, str):
                if item.strip():
                    suggestions.append(
                        {
                            "question": "",
                            "your_answer": "",
                            "better": "",
                            "why": item.strip(),
                        }
                    )
            elif isinstance(item, dict):
                suggestion = {
                    "question": str(item.get("question", "")).strip(),
                    "your_answer": str(item.get("your_answer", "")).strip(),
                    "better": str(item.get("better", "")).strip(),
                    "why": str(item.get("why", "")).strip(),
                }
                if any(suggestion.values()):
                    suggestions.append(suggestion)

    return {"score": score, "summary": summary, "suggestions": suggestions}


def grade_conversation(transcript, scenario=None, api_key=None, model=None, timeout=45):
    key = api_key or os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise FeedbackError("missing_api_key")

    cleaned = _clean_transcript(transcript)
    if not cleaned:
        raise FeedbackError("empty_transcript")

    messages = build_messages(cleaned, scenario)
    payload = {
        "model": model or os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL),
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 1200,
    }
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "Hindi Flashcards",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
            data = json.loads(body)
    except urllib.error.HTTPError as exc:
        raise FeedbackError("upstream_error", f"HTTP {exc.code}") from exc
    except Exception as exc:
        raise FeedbackError("upstream_error", str(exc)) from exc

    if not isinstance(data, dict) or data.get("error"):
        raise FeedbackError("upstream_error", "upstream error")

    choices = data.get("choices") or []
    if not choices:
        raise FeedbackError("upstream_error", "no choices")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    return parse_feedback(content)
