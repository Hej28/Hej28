"""Select the labels shown on the public profile while preserving measured totals."""
import re


# This expression is shared by the image generator and the browser's live feed.
# Delimiters and camel-case splitting keep ordinary words such as "Mail" visible.
HIDDEN_LABEL_PATTERN = (
    r'人工智能|人工智慧|机器学习|機器學習|大语言模型|大語言模型|生成式智能|生成式智慧|'
    r'(?:^|[^a-z0-9])(?:a[ .-]?i|artificial[ _-]+intelligence|machine[ _-]+learning|'
    r'deep[ _-]+learning|large[ _-]+language[ _-]+models?|llms?|codex|open[ _-]*ai|'
    r'chat[ _-]*gpt|gpt(?:[ ._-]?\d+[a-z0-9.-]*)?|co[ _-]*pilot|claude|anthropic|'
    r'gemini|deep[ _-]*seek|cursor|windsurf|codeium|aider|cline|roo[ _-]+code|'
    r'kilo[ _-]*code|kiro|trae|devin|tabnine|code[ _-]*whisperer|amazon[ _-]+q|'
    r'junie|augment[ _-]+code|qwen|llama|ollama)(?=$|[^a-z0-9])'
)
_hidden = re.compile(HIDDEN_LABEL_PATTERN, re.IGNORECASE)


def public_label(name):
    words = re.sub(r'([A-Z])([A-Z][a-z])', r'\1 \2', name)
    words = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', words)
    return not (_hidden.search(name) or _hidden.search(words))


def public_metrics(data):
    result = dict(data)
    for key in ('weekly', 'languages'):
        if key in data:
            result[key] = [row for row in data[key] if public_label(row['name'])]
    if 'weekly_details' in data:
        details = dict(data['weekly_details'])
        for key in ('editors', 'categories'):
            if key in details:
                details[key] = [row for row in details[key] if public_label(row['name'])]
        result['weekly_details'] = details
    return result
