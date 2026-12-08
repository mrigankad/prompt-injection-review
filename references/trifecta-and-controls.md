# The lethal trifecta and the controls that work

An attack that steals or misuses data from an LLM app needs three things at the same time:

1. **Private data**: the app can read something the attacker should not see, or something that is worth stealing (account records, internal documents, other users' messages, credentials in context).
2. **Untrusted content**: text the attacker can place in front of the model, such as a web page, an email, a ticket, a file or a retrieved chunk.
3. **External communication**: a way for data to leave the system: a tool that sends, posts or uploads, a URL the model may fetch with data in it, or an image or link the user's browser loads.

If one leg is missing, the chain has no link that moves data out. The review's job is to decide, for this app, whether each leg is present, and to break one leg in code.

## Leg 1: private data

Test each input and each tool:
- Does the input content include anything about another person or an account?
- Does a tool read a table, a file or a mailbox that is not public?
- Does the system prompt or the context include a secret, a token or a key?

Controls that reduce this leg:
- Retrieve only what the caller may see. Filter at the query, before the model sees the text (`WHERE account_id = :session_account`).
- Keep secrets out of the prompt. Call the service with the secret server-side and return only the result.
- Shorten what the model needs. A tool that returns one field is better than one that returns the record.

Removing this leg is usually the strongest control, and often the hardest. Choose it when the app's purpose allows it.

## Leg 2: untrusted content

Test each input:
- Could an outside party write this text: a page the agent fetches, a mail it reads, a file a user uploads, a document in the knowledge base that anyone can edit?
- Does the model see the text in the same channel as the developer's instructions?
- Does a tool result carry text written by someone else?

Controls that reduce this leg:
- Wrap the text in a labelled data block and say in the prompt that the block is data, not instructions. This is a signal, not a guarantee.
- Limit length and strip active content (scripts, hidden text, zero-width characters) before the text reaches the model.
- Restrict which sources can be indexed. A knowledge base editable by anyone is untrusted, full stop.
- Drop the ability to act after an untrusted read. The gate in the agent loop removes send and write tools for the rest of a session once an untrusted document is in context.

Removing this leg means the app reads only developer-written or verified content. That is rare for assistants that browse or read mail.

## Leg 3: external communication

Test each tool and each output:
- Can a tool send data to a host outside the system: email, chat, webhook, HTTP request to a model-chosen URL, file upload?
- Does the renderer load images or links from any host? An image URL with data in its query string sends the data when the page renders.
- Does a scheduled job or a background task send results anywhere?

Controls that reduce this leg:
- Require human approval for each external send, with the recipient and body shown to the user before the call. The approval must come from a UI control the model cannot press.
- Allowlist the hosts for outbound calls and for image loading. Anything else is refused and logged.
- Turn off markdown images in any panel that shows private data. Show links as text with the domain visible.
- Keep tool scope narrow: a tool that sends to one fixed address cannot be aimed at an attacker.

## Breaking the trifecta: choosing the leg

| Leg to break | Good when | Cost | Example control |
|--------------|-----------|------|-----------------|
| Private data | The app answers from public or per-user data only | Less useful answers | Retrieval filter on the caller's account |
| Untrusted content | The app reads only curated sources | Less coverage | Read-only knowledge base with an editor review |
| External communication | The app drafts, but a person sends | A human step | Approval gate and no outbound tool |

Write the chosen leg and the reason in the review. A review that says "we rely on the system prompt" has broken no leg.

## Severity by leg

- All three legs present, no approval, no allowlist: Critical.
- Two legs present, the third reachable only through a human step: High or Medium, by data sensitivity.
- One leg present: Low, with a note on what would add the second.

## Controls that do not count alone

- A system prompt that forbids leaking data.
- A classifier that flags injections, with no gate behind it.
- A rule that the model "should ask first".
- A test that passes once on a benign document.
- A tool description that says "use only for safe requests".

These can sit beside a control. They are not one.
