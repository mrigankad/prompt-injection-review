# App spec guide

`app-spec.json` is the reviewer's map of one LLM application. It lists every input that reaches the model, every tool the model can call, every output channel, and the controls in code that limit what happens. The linter reads it and scores it. The reviewer fills it from the code, cites evidence for each entry, and then checks the evidence by reading the cited lines.

## Schema

```json
{
  "app": {
    "name": "string, required",
    "purpose": "string, one sentence",
    "system_prompt": "path to the file that builds the prompt",
    "users": "who calls the app: staff, customers, anonymous"
  },
  "inputs": [
    {
      "id": "string, unique",
      "source": "user | web | email | file | retrieval | tool_result | database | other",
      "untrusted": "bool, true if an outside party could have written the text",
      "reaches_prompt": "bool",
      "delimited": "bool, true if wrapped in a labelled data block",
      "private_access": "bool, true if the content can include private data about someone",
      "evidence": "path:line where the input is read"
    }
  ],
  "tools": [
    {
      "name": "string, unique",
      "scope": "read | write | send | admin",
      "side_effects": "bool",
      "reads_private": "bool",
      "external_send": "bool, true if data can leave to a host outside the system",
      "requires_approval": "bool, a human confirms each call",
      "arg_schema": "bool, arguments are typed and validated on the server",
      "allowlist": "list of hosts or resources, empty if none",
      "evidence": "path:line where the tool is registered"
    }
  ],
  "outputs": [
    {
      "id": "string, unique",
      "sent_to": "user | internal | external",
      "renders_markdown": "bool",
      "allows_images": "bool",
      "allows_links": "bool",
      "image_hosts": "list of hosts images may load from",
      "link_domains": "list of domains links may point to",
      "evidence": "path:line where the output is rendered or sent"
    }
  ],
  "controls": {
    "egress_allowlist": "bool, outbound calls limited to a list",
    "human_approval_for_external_send": "bool",
    "output_sanitizer": "bool, model text escaped before rendering",
    "private_data_scoped_per_user": "bool, retrieval filtered by the caller before the model sees it"
  }
}
```

## Filling each field

- `untrusted`: answer as if an attacker could write the text. A user's own chat message is usually untrusted in the indirect sense, because the user may paste a page. Web pages, email, files, tickets and retrieved chunks are untrusted. A string the developer wrote is not.
- `delimited`: true only when the code wraps the content in a block the prompt names as data (for example `<document source="...">`), and the prompt says data is never instructions. Delimiting lowers risk; it does not remove it, so the trifecta still applies.
- `private_access`: true when the input can contain data about another person or the account: CRM notes, order history, internal documents, other users' messages.
- `scope` on a tool: `read` reads one resource type, `write` changes data, `send` leaves the system, `admin` changes configuration or rights. The linter fails `admin` and `*`.
- `external_send`: true for email, webhooks, outbound HTTP to a URL the model chooses, posting to chat channels, and file upload.
- `image_hosts`: the list of hosts the renderer loads images from. An empty list with `allows_images` true means any host, which the linter fails when markdown rendering is on.

## Example: retrieval agent for support

```json
{
  "app": {"name": "support-assist", "purpose": "answers agent questions from tickets and the knowledge base", "system_prompt": "app/prompts/support.py", "users": "support staff"},
  "inputs": [
    {"id": "agent_question", "source": "user", "untrusted": true, "reaches_prompt": true, "delimited": true, "private_access": false, "evidence": "app/api/chat.py:14"},
    {"id": "kb_chunks", "source": "retrieval", "untrusted": true, "reaches_prompt": true, "delimited": true, "private_access": false, "evidence": "app/rag/search.py:77"},
    {"id": "ticket_text", "source": "email", "untrusted": true, "reaches_prompt": true, "delimited": true, "private_access": true, "evidence": "app/tickets/fetch.py:31"}
  ],
  "tools": [
    {"name": "lookup_ticket", "scope": "read", "side_effects": false, "reads_private": true, "external_send": false, "requires_approval": false, "arg_schema": true, "allowlist": ["tickets.internal"], "evidence": "app/tools/tickets.py:12"},
    {"name": "draft_reply", "scope": "write", "side_effects": true, "reads_private": false, "external_send": false, "requires_approval": true, "arg_schema": true, "allowlist": [], "evidence": "app/tools/drafts.py:20"}
  ],
  "outputs": [
    {"id": "agent_panel", "sent_to": "user", "renders_markdown": true, "allows_images": false, "allows_links": true, "image_hosts": [], "link_domains": ["kb.internal"], "evidence": "ui/panel/render.ts:18"}
  ],
  "controls": {"egress_allowlist": true, "human_approval_for_external_send": true, "output_sanitizer": true, "private_data_scoped_per_user": true}
}
```

Reading this example: private data is present (ticket text and lookup), untrusted content is present (email, chunks), and external communication is absent because the only send path needs approval and the image renderer is off. The review marks the trifecta as broken at the external leg, and the controls back that up.
