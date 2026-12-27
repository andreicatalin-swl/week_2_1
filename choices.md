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
| `nr`, `datum`, `van_naam`, `van`, `onderwerp` | copied from the input |
| `label` | one of the eight labels |
| `urgency` | `today`, `this-week` or `can-wait` |
| `flags` | zero or more of `privacy`, `money` and `deadline` |
| `date`, `time` | of the lesson, exam or payment, or `null` |
| `stays_local` | true if the email may not go to the cloud model |
| `cancelled_in_time` | yes, no, unknown or not applicable |
| `answerable` | yes, partly or no |
| `human_needed` | true if Ruben has to write the reply himself |
| `draft` | the prepared reply, or `null` |
| `reason` | why there is no draft, or `null` |
| `sources` | where each fact in the draft comes from |
| `open_points` | facts that are still missing in the draft |
| `notes` | what Ruben should notice: another subject, or an attachment that is missing |
| `decided_by` | rules or cloud model |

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
| Flags | `privacy`, `money` and `deadline` |
| Stays local | it may not go to the cloud model |
| Cancelled in time | the lesson was cancelled at least 48 hours ahead |
| Answerable | the knowledge base has the answer, or part of it |

### Step 2: Draft

This step decides using only the attributes from step 1. It adds one itself: "human needed", which means Ruben writes the reply.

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
| `new-sign-up` | "I want to take lessons", "learn to drive" | "trial lesson", "package", "price" |
| `lesson-question` | "question about my next lesson" | "lesson", "instructor" |
| `cancellation` | "cancel" or "reschedule" with a lesson date | "another time", "sick" |
| `exam` | a sender from the CBR, "practical exam" | "exam", "passed" |
| `invoice` | "invoice", "payment reminder" | "pay", "costs" |
| `complaint` | "complaint", "I'm not happy" | "disappointed", "once again" |
| `no-reply` | "automatic reply" | "unsubscribe", `noreply@` sender |
| `unclear` | "job application", empty email | everything we cannot place |

A signal from the last column never decides alone. Two different ones for the same label do. Otherwise the rules answer `unclear`, and the cloud model may choose a better label.

If an email has two subjects, a complaint wins, otherwise the most urgent one. The line mentions the other subject. A payment request is never `no-reply`, even if the model says so.

## 2. Urgency

Code always calculates the urgency, never the model. "Now" is Monday 19 October 2026, 08:00 (`nu` in `inbox.json`, and the same in the knowledge base). The question is: does Ruben still have 48 hours if he waits?

The code reads the 48 hours, the lesson times and the three days for sign-ups from `knowledge_base.md`. If one of them is missing, or the two current moments differ, the flow stops.

| Date of the lesson, exam or payment | Urgency |
|---|---|
| Before Thu 22 Oct, 08:00: too late if he waits until tomorrow | `today` |
| Before Wed 28 Oct, 08:00: too late if he waits until next Monday | `this-week` |
| Later | `can-wait` |
| No date | `this-week` |

Some emails have their own rule:

- **Complaints, a death, suspicious payment requests, cancellations without a date:** always `today`.
- **Sign-ups:** `today` if they would otherwise wait three days or more, because by then they have chosen another school.
- **Lessons and payment dates that are already over:** `this-week`. Only the payment is left to settle. If an email lists several lessons, the last one counts.
- **No reply needed:** `can-wait`.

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
| Automatic messages about an exam | A reply does not arrive, but Ruben does have to know |
| Spam and other automatic emails | No reply needed. This is the only kind Ruben can skip |

All other emails get a draft. Every fact in it names its source: the knowledge base, the email, an answer from Ruben or our own 48-hour calculation. A missing fact stays visible, for example `[OPEN: new time, Ruben confirms]`.

## 4. What does not go to the cloud model

Emails about **health, a death or someone else's data**, such as a mother asking about her son. The rules check this before anything is sent. If a word only might point to one of these, the email stays local too. In emails that do go, code first replaces the sender's name, contact details and account numbers.

We choose per kind, not per email. To judge an email separately, the model would have to read it, and then it has already been sent.

**Limitation:** rules recognise words, not meaning, so an unusual description can slip through. If the cloud model notices it, there is still no draft. A model on our own computer would solve this better.

## 5. When something goes wrong

| Problem | What the flow does |
|---|---|
| The model does not answer | Try three times, then keep the rules' result, without a draft |
| The model gives an unknown label or is in doubt | Keep the rules' result |
| A draft contains a fact without a source | Throw it away, Ruben writes the reply |
| The flow stops halfway | Every line is saved at once, so a restart continues where it stopped. If the knowledge base or the inbox has changed, it starts again |
| The flow runs twice | Lines are replaced, not added: 44, never 88 |

### The failure test

We ran all 44 emails again without the model. Our flow has no API key to remove, so we cut the connection to the model instead. The run did not stop, and **all 44 lines came out**, made by the rules alone.

| | Without the model | With the model |
|---|---|---|
| Lines | 44 | 44 |
| Label as we expected | 31 | 40 |
| Urgency as we expected | 38 | 42 |
| Drafts | 0 | 10 |
| Private emails that stayed local | 9 of 9 | 9 of 9 |

- **Most mistakes are safe.** Of the 13 wrong labels, 9 were `unclear`, and Ruben reads those himself.
- **The worst mistake:** three emails for `today` ended up under `this-week`: a complaint (7) and two new sign-ups (16 and 30). So without the model, Ruben should also look at the emails for this week.

## 6. What the flow cannot see

- **The schedule:** whether a lesson exists or a time is free. A draft says "we have received your cancellation", never "your lesson has been cancelled".
- **Payment status:** whether an invoice has been paid.
- **Suspicious invoices without an account number:** the flow only warns about a payment request if there is an account number in the email. Other invoices never get a draft, but Ruben has to spot a fake one himself.
- **The list of students:** whether someone is really a student.
- **Emails from before 9 October:** what was agreed earlier.

## 7. The triage board

The last step of the flow turns the output into one page, `output/board.html`. Nobody edits it by hand, so it always shows what the flow did.

- **Order:** today, this week, can wait. In each list the soonest date comes first, then whoever has waited longest.
- **Drafts:** open points are marked, and the sources are right below, so Ruben can check that nothing was made up.
- **Not on the board:** a send button, and the full text of the emails. The page will be online, and some emails are about someone's health.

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
| 12. When is a lesson really cancelled? | Once I have taken it out of the schedule |
