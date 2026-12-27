# Choices: Rijschool Brandeveen's inbox

The flow sorts every email and writes a draft for the easy ones. It cannot send anything: Ruben reads every draft and sends it himself.

## Input and output

**Input: one email from `inbox.json`**

| Field | Comment |
|---|---|
| `nr` | number of the email |
| `bestand` | file name, not used |
| `message_id` | unique ID of the email |
| `in_reply_to` | ID of the email it replies to, or `null` |
| `datum` | date and time of the email |
| `van_naam` | sender's name |
| `van` | sender's email address |
| `aan` | recipient's email address |
| `onderwerp` | subject |
| `bijlagen` | list of attachments, can be empty |
| `tekst` | the message itself |
| `nu` | the current moment, given once for the whole inbox |

**Output: one record per email**

| Field | Comment |
|---|---|
| `nr` | copied from the input |
| `van_naam` | copied from the input |
| `onderwerp` | copied from the input |
| `label` | one of the eight labels |
| `urgentie` | urgency: `vandaag` (today), `deze-week` (this week) or `kan-wachten` (can wait) |
| `vlaggen` | flags: zero or more of `privacy`, `geld` (money) and `termijn` (deadline) |
| `blijft_lokaal` | stays local: true if the email may not go to the cloud model |
| `op_tijd_afgezegd` | cancelled in time: `ja` (yes), `nee` (no), `onbekend` (unknown) or `nvt` (not applicable) |
| `beantwoordbaar` | answerable: `ja` (yes), `deels` (partly) or `nee` (no) |
| `mens_nodig` | human needed: true if Ruben has to write the reply himself |
| `concept` | draft: the prepared reply, or `null` |
| `reden` | reason: why there is no draft, or `null` |
| `bronnen` | sources: where each fact in the draft comes from |
| `open_punten` | open points: facts that are still missing in the draft |
| `beslist_door` | decided by: `regels` (rules) or `cloudmodel` |

## The workflow

### Step 1: Sort

Every email gets a complete set of attributes. The rules fill them in first. If the email may leave our computer, the cloud model does it again and its answer wins.

```
                          EMAIL
                            ↓
               RULES assign all attributes
                            ↓
                      Stays local?
           ┌────────────────┴────────────────┐
          yes                               no
           │                                 ↓
           │                  CLOUD MODEL assigns them again
           │                                 ↓
           │                           Valid answer?
           │                     ┌───────────┴───────────┐
           │                    no                      yes
           ↓                     ↓                       ↓
    Keep the rules'       Keep the rules'         Use the model's
      attributes            attributes              attributes
           │                     │                       │
           └────────────────┬────┴───────────────────────┘
                            ↓
                    FINAL ATTRIBUTES
```

| Attribute | What it says |
|---|---|
| Label | what the email is about |
| Urgency | when Ruben has to deal with it |
| Flags | `privacy`, `geld` (money) and `termijn` (deadline) |
| `blijft-lokaal` (stays local) | it may not go to the cloud model |
| Cancelled in time | the lesson was cancelled at least 48 hours ahead |
| Answerable | the knowledge base has the answer, or part of it |

### Step 2: Draft

This step decides using only the attributes from step 1. It adds one itself: `mens-nodig` (human needed), which means Ruben writes the reply.

```
                  FINAL ATTRIBUTES
                          ↓
                    Reply needed?
          ┌───────────────┴───────────────┐
         no                              yes
          │                               ↓
          │                         Human needed?
          │                 ┌─────────────┴────────────┐
          │                yes                        no
          │                 │                          ↓
          │                 │             CLOUD MODEL writes a draft
          │                 │                          ↓
          │                 │                    Valid draft?
          │                 │                 ┌────────┴────────┐
          │                 │                no                yes
          ↓                 ↓                 ↓                 ↓
      NO DRAFT          NO DRAFT          NO DRAFT            DRAFT
   No reply needed      Says why        Draft failed      With sources
                        For Ruben         For Ruben     For Ruben to send
          │                 │                 │                 │
          └─────────────────┴────────┬────────┴─────────────────┘
                                     ↓
                            ONE LINE PER EMAIL
                                     ↓
                           RUBEN'S TRIAGE BOARD
```

- **Reply needed?** Not for spam and automatic emails.
- **Human needed?** Yes for every other kind of email in part 3.
- **Valid draft?** Only if the model answers and every fact has a source.

## 1. How we recognise each label

| Label | Almost always right | Fits more than one label |
|---|---|---|
| `nieuwe-aanmelding` (sign-up) | "ik wil beginnen met rijles" | "proefles", "pakket", "prijs" |
| `lesvraag` (lesson question) | "vraag over mijn volgende les" | "les", "instructeur" |
| `afzegging` (cancellation) | "afzeggen" or "verzetten" with a lesson date | "annuleren", "ziek" |
| `examen` (exam) | a sender from the CBR, "praktijkexamen" | "examen", "geslaagd" |
| `factuur` (invoice) | "factuurnummer", "aanmaning" | "betalen", "kosten" |
| `klacht` (complaint) | "klacht", "ik ben ontevreden" | "jammer", "alweer" |
| `geen-antwoord` (no reply) | "automatisch antwoord" in the subject | "uitschrijven", `noreply@` sender |
| `onduidelijk` (unclear) | "sollicitatie", empty email | everything we cannot place |

A signal from the last column never decides alone. Two different ones for the same label do. Otherwise the rules answer `onduidelijk`, and the cloud model may choose a better label.

If an email has two subjects, a complaint wins, otherwise the most urgent one. The line mentions the other subject.

## 2. Urgency

Code always calculates the urgency, never the model. "Now" is Monday 19 October 2026, 08:00 (`nu` in `inbox.json`). The question is: does Ruben still have 48 hours if he waits?

| Date of the lesson, exam or payment | Urgency |
|---|---|
| Before Thu 22 Oct, 08:00: too late if he waits until tomorrow | `vandaag` (today) |
| Before Wed 28 Oct, 08:00: too late if he waits until next Monday | `deze-week` (this week) |
| Later | `kan-wachten` (can wait) |
| No date | `deze-week` |

Some emails have their own rule:

- **Complaints, a death, suspicious payment requests, cancellations without a date:** always `vandaag`.
- **Sign-ups:** `vandaag` if they would otherwise wait three days or more, because by then they have chosen another school.
- **Lessons that are already over:** `deze-week`. Only the payment is left to settle.
- **No reply needed:** `kan-wachten`.

**Does the student have to pay?** We count from the moment the email **arrived**, not from when Ruben reads it. Otherwise students pay for his full inbox. An email from Saturday 10:00 that cancels a lesson on Monday 14:00 is 52 hours ahead, so it is free.

## 3. When we do not make a draft

| Kind of email | Why not |
|---|---|
| Health, a death, someone else's data | A standard reply hurts, or tells the wrong person something |
| Invoices and payments | We cannot see what has been paid, and a fake invoice can look better than a real one |
| Complaints | We only know one side, and the student wants to hear from Ruben |
| Unclear emails | If we do not know what it is, we do not know what to reply |
| Cancellations that are late, over or without a clear date | It may cost the student money, and only Ruben makes exceptions |
| Questions the knowledge base cannot answer | We would have to make something up |
| Good news, such as a passed exam | Ruben wants to congratulate students himself |
| Spam and automatic emails | No reply needed. This is the only kind Ruben can skip |

All other emails get a draft. Every fact in it names its source: the knowledge base, the email or an answer from Ruben. A missing fact stays visible, for example `[OPEN: nieuwe tijd, Ruben bevestigt]` (new time, Ruben confirms).

## 4. What does not go to the cloud model

Emails about **health, a death or someone else's data**, such as a mother asking about her son. The rules check this before anything is sent. If a word only might point to one of these, the email stays local too. In emails that do go, code first replaces the sender's name, contact details and account numbers.

We choose per kind, not per email. To judge an email separately, the model would have to read it, and then it has already been sent.

**Limitation:** rules recognise words, not meaning, so an unusual description can slip through. If the cloud model notices it, there is still no draft. A model on our own computer would solve this better.

## 5. When something goes wrong

| Problem | What the flow does |
|---|---|
| The model does not answer | Try three times, then keep the rules' result, without a draft |
| The model gives an unknown label or is in doubt | Keep the rules' result |
| A draft contains a fact without a source | Throw it away, `mens-nodig` |
| The flow stops halfway | Every line is saved at once, so a restart continues where it stopped |
| The flow runs twice | Lines are replaced, not added: 44, never 88 |

## 6. What the flow cannot see

- **The schedule:** whether a lesson exists or a time is free. A draft says "we have received your cancellation", never "your lesson has been cancelled".
- **Payment status:** whether an invoice has been paid.
- **The list of students:** whether someone is really a student.
- **Emails from before 9 October:** what was agreed earlier.

## Questions for Ruben

> **These answers are made up. They do not come from Ruben.** He has not answered yet, and we only use them to build and test the flow. They must be replaced by his real answers before the final run.

**Part 1: how the flow should work**

| Question | Made-up answer |
|---|---|
| 1. May an outside AI service read most of your emails? | Yes |
| 2. From which moment does the 48-hour rule count? | When the email arrives |
| 3. Which emails do you always want to answer yourself? | Complaints, invoices and payments, late cancellations, job applications, passed exams |
| 4. Which emails can't wait until tomorrow? | Complaints, suspicious invoices, new students who have waited almost three days, cancellations where I can still fill the slot |
| 5. When should we warn you about an invoice? | The account number is different from last time, it asks me to pay urgently, or the sender is new |
| 6. What should a new student do after asking about prices? | Book a trial lesson |

**Part 2: missing facts**

These answers improve the drafts, but only on these subjects. The knowledge base will never be complete, so the flow never guesses: a missing fact becomes an open point, or the email goes to Ruben.

| Question | Made-up answer |
|---|---|
| 7. Do you offer an automatic car? | No |
| 8. Do students take the exam in the car they have lessons in? | Yes |
| 9. Can someone sign up before they are old enough for lessons? | Yes |
| 10. What should we tell students who ask about theory lessons? | I'll give them the details myself |
| 11. Can a student move an exam? | I decide each time |
