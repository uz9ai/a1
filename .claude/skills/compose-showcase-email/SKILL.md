---
name: compose-showcase-email
description: |
  Compose a project showcase email draft by scanning the project folder
  to understand its purpose and objectives. Adjusts tone based on audience.
  Use when users want to share project accomplishments with boss, friends,
  or for personal documentation.
---
# Compose Project Showcase Email

This skill scans project files to extract the project's purpose, objectives, and results, then composes a showcase email tailored to the specified audience.

## Audience-Specific Tone Guidelines

| Audience | Tone | Key Characteristics |
|----------|------|---------------------|
| **BOSS** | Formal, professional | Results-focused, concise, business impact, executive summary style |
| **FRIEND** | Humorous, witty | Playful language, inside jokes, fun accomplishments, conversational |
| **SELF** | Brief, bullet-only | Short bullets, key wins only, personal reference style |

## Email Structure by Audience

### BOSS Format
```
Subject: Project Completion: [Project Name]

Dear [Name],

I am pleased to announce the completion of [Project Name].

OBJECTIVE:
[Brief 1-2 sentence objective]

RESULTS:
- [Key result 1]
- [Key result 2]
- [Business impact if applicable]

[Optional: Next steps or handover notes]

Best regards,
[Your name]
```

### FRIEND Format
```
Subject: Finished! 🎉 [Project Name]

Hey [Name],

Guess what? I just shipped [Project Name]!

WHAT IT DOES:
[Objective in fun terms]

THE GOOD STUFF:
- [Result 1 with humor]
- [Result 2 with humor]

[Optional: Funny bug story or challenge overcome]

Cheers!
[Your name]
```

### SELF Format
```
- [Project Name]: [One-line objective]
- Key wins: [Bullet 1], [Bullet 2]
- [Optional: One line on challenges/lessons]
```

## Workflow

### Step 1: Gather Context
Collect information from these sources:

| Source | What to Find |
|--------|--------------|
| **README.md** | Project name, purpose, objectives, use cases |
| **package.json / pyproject.toml** | Project name, version |
| **docs/** | Any documentation on goals |
| **Source files** | Comments or docstrings describing functionality |
| **Test files** | What the project is tested to do |

### Step 2: Synthesize Project Summary

Extract:
1. **Project Name** - From README, package.json, or directory name
2. **Core Objective** - What problem it solves or what it does
3. **Key Results** - Measurable outcomes, features delivered, or accomplishments

### Step 3: Compose Email

Apply audience-specific tone guidelines above. Keep it brief (a few lines for SELF, 2-3 short paragraphs for BOSS/FRIEND).

### Step 4: Save Output

Write to `{audience}.md` in the current working directory.

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | README.md, package.json, main source files for purpose/objective |
| **Conversation** | User's specified audience (boss/friend/self) |
| **Skill References** | Email patterns from `references/email-patterns.md` |

## Output Specification

- **File name**: `{audience}.md` (e.g., `boss.md`, `friend.md`, `self.md`)
- **Format**: Markdown with subject line and email body
- **Language**: English
- **Length**: Brief (BOSS/FRIEND: ~150-250 words, SELF: ~50-100 words)

## Error Handling

| Situation | Action |
|-----------|--------|
| No README found | Scan for package.json, pyproject.toml, or main source files |
| Multiple possible objectives | Prioritize README objective, then primary use case |
| Unclear project name | Use current directory name |
