# Email Composition Patterns

## Professional Email Guidelines (BOSS)

### Opening Lines
- "I am pleased to announce..."
- "I am writing to inform you that..."
- "I would like to share the successful completion of..."
- "It is my pleasure to report that..."

### Results-Focused Language
- "Delivered [X] capability..."
- "Achieved [metric/improvement]..."
- "Successfully implemented..."
- "Resulted in [outcome/impact]..."

### Closing Phrases
- "Please let me know if you have any questions."
- "I would be happy to discuss further."
- "Best regards,"
- "Thank you for your support."

## Humorous Email Guidelines (FRIEND)

### Playful Openers
- "Guess what? I just shipped..."
- "Boom! [Project name] is live!"
- "Good news everyone — I finished [project]!"
- "Another one bites the dust... of completion! 🎉"

### Witty Result Framing
- "It actually works. Most of the time. 👀"
- "Zero cats were harmed in the making of this project."
- "It compiles on the first try? Miracles do happen."
- "The tests pass. I'm as surprised as you are."

### Casual Closings
- "Cheers!"
- "Until the next bug..."
- "TL;DR: It works, you're welcome 😎"
- "That's a wrap!"

## Brief Summary Guidelines (SELF)

### When to Use
- Quick personal reference
- Portfolio entries
- Sprint retrospective notes
- Quick Slack updates

### Style
- Direct, no fluff
- Action-oriented
- Personal voice (past tense, first person)
- Focus on wins and key learnings

## Project Scanning Patterns

### Priority Order for Objective Extraction

1. **README.md** - Usually contains the clearest purpose statement
2. **package.json / pyproject.toml** - Name and description field
3. **Main source files** - Look for module docstrings, JSDoc, or inline comments
4. **Documentation files** - docs/*.md, CONTRIBUTING.md
5. **Test files** - Can reveal intended functionality

### What to Extract

| Field | Where to Find | Example |
|-------|---------------|---------|
| Project Name | README title, package.json name | "Todo App" |
| Core Purpose | README intro, docstrings | "A task management tool" |
| Use Cases | README examples, docs | "Organize daily tasks" |
| Key Results | Implicit from features | "Built REST API", "Added auth" |

## Tone Examples

### Same Project, Different Audiences

**Project**: Built a weather dashboard that fetches data from 3 APIs

**BOSS**:
> "I am pleased to announce the completion of the Weather Dashboard project. The application aggregates real-time weather data from multiple sources, providing users with comprehensive weather forecasts. Key results include successful integration of three weather APIs and a 40% reduction in data fetch latency."

**FRIEND**:
> "The Weather Dashboard is officially alive! Three APIs walked in, one dashboard walked out. It even handles API failures gracefully — because yes, I learned from past... experiences. ☀️"

**SELF**:
> - Weather Dashboard: Aggregates 3 APIs for real-time forecasts
> - Wins: 40% latency reduction, graceful error handling
> - Challenge: API rate limits

## Common Pitfalls to Avoid

### BOSS
- Don't overshare technical details
- Avoid jargon without context
- Don't be too casual

### FRIEND
- Don't be unprofessional
- Avoid inside jokes that exclude readers
- Don't overdo the humor

### SELF
- Don't write full sentences
- Avoid excessive detail
- Don't include future to-dos
