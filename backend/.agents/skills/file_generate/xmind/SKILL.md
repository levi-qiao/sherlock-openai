---
name: xmind
description: >
  XMind mind map parse, create, and update. Use when the user asks to parse or open an
  XMind file, create or generate a new mind map, update or edit an existing .xmind,
  convert XMind to Markdown, or inspect mind map content. Supports XMind 8 and XMind Zen
  / 2020+; uses Markdown as session memory for follow-up edits.
version: 0.2.0
---

# XMind Mind Map Skill

This skill provides full handling of XMind files (`.xmind`): parse, create, and update. A companion Python script performs file operations and converts mind map content to Markdown as session-level memory so the user and model can keep iterating.

## Tool script

This skill depends on `scripts/xmind_tool.py` (relative to this skill directory), using only the Python standard library (no third-party dependencies). Run it as:

```bash
python skills/xmind/scripts/xmind_tool.py --session <session-id> <command> [args...]
```

### Session management

All commands require `--session <id>` to isolate memory files per conversation.

**How to obtain a session ID (in order):**

1. From context: if the thread already has a session ID from a prior use of this skill, reuse it.
2. Otherwise: before the first call, generate a UUID v4 string (e.g. `f47ac10b-58cc-4372-a567-0e02b2c3d479`) and reuse it on later calls.

- Memory file path: `/tmp/skills-xmind-parsed/<session-id>/<filename>.md`

## Supported formats

| Format | Version | Internal layout | Detection |
|--------|---------|-----------------|-----------|
| Zen | XMind Zen / 2020+ | ZIP containing `content.json` | Automatic |
| Legacy | XMind 8 | ZIP containing `content.xml` | Automatic |

New files default to Zen; when updating an existing file, keep its original format.

## Markdown representation

Parsed Markdown uses an indented list structure, for example:

```markdown
# Sheet: Sheet title

## Central topic

> Labels: label1, label2
> Link: https://example.com
> Markers: priority-1
> Notes for the central topic

- Branch one  {labels: important}  {link: https://example.com}
  > Notes for branch one
  > Notes can span multiple lines
  - Child 1.1  {markers: task-done, priority-1}
    - Grandchild 1.1.1
  - Child 1.2
- Branch two
  - Child 2.1
  - Child 2.2
```

**Format notes:**

- `# Sheet: title` — sheet title (separate multiple sheets with `---`)
- `## title` — central topic
- `- content` — node; two-space indent per level
- `{labels: ...}` — inline label metadata
- `{link: ...}` — inline link metadata
- `{markers: ...}` — inline marker / icon metadata
- `> content` — node notes (blockquote, directly under the node)
- Central-topic metadata uses top-level blockquotes (`> Labels:`, `> Link:`, `> Markers:`)

## Core workflows

### Scenario 1: Parse an XMind file

**Triggers:** “parse xmind”, “open mind map”, “view xmind content”, “xmind to markdown”

**Steps:**

1. **Confirm path:** verify the user-provided `.xmind` path exists.
2. **Parse:** run:

   ```bash
   python skills/xmind/scripts/xmind_tool.py --session <session-id> parse <file.xmind>
   ```

3. **Present results:** show the Markdown — overall structure, hierarchy, labels, notes, links, etc.
4. **Remember memory path:** the trailing `<!-- memory_file: ... -->` comment holds the memory path; keep it for follow-up steps.
5. **Guide next steps:** invite the user to ask questions, request edits, or export.

### Scenario 2: Create an XMind file

**Triggers:** “create xmind”, “new mind map”, “generate xmind”

**Steps:**

1. **Gather requirements:** agree on structure — central topic, main branches, children, labels, notes, links, etc.
2. **Produce Markdown** following the representation rules above.
3. **Write temp Markdown and create:**

   ```bash
   python skills/xmind/scripts/xmind_tool.py --session <session-id> create <output.xmind> <temp.md> [--format zen|legacy]
   ```

4. **Confirm:** report success and the output path.
5. **Memory:** a memory file is created automatically for later edits.

**Format choice:**

- Default: Zen (modern, broad compatibility).
- If the user explicitly needs XMind 8 compatibility, pass `--format legacy`.

### Scenario 3: Update an XMind file

**Triggers:** “update xmind”, “edit mind map”, “modify xmind”

**Steps:**

1. **Load current content:**
   - If there is a memory file from an earlier parse:

     ```bash
     python skills/xmind/scripts/xmind_tool.py --session <session-id> memory <file.xmind>
     ```

   - If not, parse first:

     ```bash
     python skills/xmind/scripts/xmind_tool.py --session <session-id> parse <file.xmind>
     ```

2. **Clarify edits:** e.g. add/remove branches or nodes, change text, labels, notes, or hierarchy.
3. **Edit Markdown** on top of the memory file; keep the format valid.
4. **Write updated Markdown** to a temp file.
5. **Apply update:**

   ```bash
   python skills/xmind/scripts/xmind_tool.py --session <session-id> update <file.xmind> <modified.md>
   ```

6. **Confirm:** report success and a short summary of changes.

### Scenario 4: Continue from memory

When the user refers again to an `.xmind` already parsed in the same session:

1. **Read memory:** use the `memory` command to load prior Markdown.
2. **Answer from content:** respond based on that Markdown.
3. **Supported follow-ups:** summarize the map, search nodes, analyze structure, suggest improvements, or reformat (outline, table, etc.).

## Notes

- Parsing and creation touch the filesystem — confirm paths before running.
- Updates overwrite the original file; if the user did not ask to replace in place, suggest backup or save-as.
- Memory under `/tmp/skills-xmind-parsed/<session-id>/` may be cleared by the OS after the session.
- For corrupt `.xmind` (invalid ZIP or missing content files), report the specific error.
- Images embedded in XMind are not represented in Markdown; only text structure and metadata are handled.
