# Privacy details — draft for the owner's approval (E2E1d)

Drafted by the assistant on 2026-12-14 from what the code does today and from the terms, version 2 (`consent-in-en-2`,
approved by the owner on 2026-12-11). `{responsible}` and `{contact}` are filled by the service from two settings the
owner puts in `.env` (`PRIVACY_RESPONSIBLE_NAME`, `PRIVACY_CONTACT_EMAIL`; decision E163); neither is written here.
Nothing in it is shown to anyone until the owner approves it word for word.

What the assistant could not settle from the code is listed at the end, for the owner to decide.

---

## Privacy details

### Who is responsible

{responsible} is responsible for the personal data Feeltriva handles (its "data fiduciary" under India's Digital
Personal Data Protection Act, 2023). For a question, a request or a complaint about your data, write to {contact}.

### What we collect

- For your account: your email address and your password. The password is kept only in a protected form that cannot be
  read back.
- For a check: what you write, your answers, your age and the other details you choose to give, the details we
  understood from them, and the result shown to you.

We do not ask for your name, address or phone number. If you write them in a message, they are handled like the rest of
the message.

### Why we use it

- To run the check you asked for: to understand what you describe, ask follow-up questions, and show you a result and a
  summary.
- To keep the service safe and working: we keep a short record of what was done and when, without your words.
- To improve Feeltriva, as the terms you agreed to say: only a copy without what could identify you is used.

We do not sell your data, do not use it for advertising, and use no analytics or tracking tools.

### Who else handles it

What you write is sent to Anthropic, a company in the United States, whose language model reads it to understand your
symptoms, and which writes the short explanation of a possible condition from the names of your details and our
reviewed sources. Anthropic receives the words you write, never your account or your email address. It handles them on
our behalf, outside India.

No one else receives your data, unless the law requires it.

### How long we keep it

- A conversation is kept for 30 days and then deleted. You can delete it yourself at any time before that.
- Copies of conversations in our backups are deleted when they are 30 days old.
- Our record of what was done stops naming your conversation after 30 days.
- The copy without what could identify you (no name, account or email address; names, phone numbers, email addresses
  and places removed from what you wrote; your age as a range) is kept and used to improve Feeltriva, also after the
  conversation is deleted.
- Your account is kept until you ask us to delete it. To do that, write to {contact}.

### In your browser

While you are signed in, this browser tab keeps your sign-in until you sign out or close the tab. The browser also
remembers two display choices (whether the menu is folded, and whether new checks are kept in your list). Your health
details are never stored in the browser.

### Your rights

You can ask us for a summary of the data we hold about you and of who it was shared with; ask us to correct, complete
or update it; and ask us to delete it. You can delete a conversation yourself at any time, which is also how you take
back your agreement for it; the copy without what could identify you is kept, as the terms say. You can name someone to
use these rights for you if you die or cannot act yourself.

Write to {contact}. If you are not satisfied with our answer, you can complain to the Data Protection Board of India.

### Keeping it safe

Conversations are stored encrypted. Only you can open your own conversations; our staff who review medical content see
no conversations.

### Who Feeltriva is for

Adults aged 18 or over, in India, answering about themselves.

### Changes

When these details change, the new version is shown to you before your next check.

---

## Not settled by the code: for the owner

1. Where the service will run (the hosting company and country). Today it runs on a developer's machine; the text says
   nothing about hosting. If the databases will be outside India, the section "Who else handles it" should say so.
2. A time within which a request or complaint is answered. The text promises none.
3. Deleting an account is done by writing to the contact; the app has no button for it yet.
4. Anthropic's own terms on keeping what it receives are not described; the owner reviewed the provider's data terms
   (`LLM_DATA_TERMS_RECORD`).
