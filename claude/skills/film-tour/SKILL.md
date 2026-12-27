---
name: film-tour
description: "Film a product's public tour from the live app: one captioned end-to-end film, then a short looping clip for each feature. Use for a demo video, a “how it works” page, or to replace a fake sample or demo page."
---

# Film a product tour

An excellent tour lets a stranger from the product's trade say what it does after one screen, and want it after one minute, with the sound off.
Every frame is the live product doing a real job, so filming is also the hardest product test the app has had: expect to fix the product, and film again.

[Set the bar](../be-ambitious/SKILL.md#set-the-bar) against the best tour page in the product's own trade.
To prove that flows work, with failures kept in, use [prove-journeys](../prove-journeys/SKILL.md); a tour shows only what already works.

## 1. Choose one job

Pick one real job that passes through every feature worth showing, and write the shot list in the order the job happens.
Open on the problem the customer already has, never on sign-in or setup.
Each shot names the person acting, the press, and the result that must be readable on screen.
Leave out any feature that is not live for a new customer today.

Done when each feature has one shot, and each claim you plan to write beside it has a screen that proves it.

## 2. Run the job on the live product

Create a clearly made-up company on production, with inboxes you own for everyone it writes to, and real documents you may publish.
Run the whole job once without filming. Check each result against the source documents yourself: a wrong number in a demo is a wrong number in the product.
Fix what you find in the product and ship it before filming that shot.

Done when the job has run from start to finish and you have checked every number and quoted sentence that will be on camera.

## 3. Record the takes

Copy `scripts/` to a remote machine that has a browser, `ffmpeg` and Pillow; recording on a busy laptop drops frames.
Copy `tour.example.json` to `tour.json` and fill it in. `record.mjs` opens with a complete example of a take.

- Film at phone size. A desktop screen shrunk into a page or a phone cannot be read.
- Load everything before `roll()`: pictures that arrive late are the most common bad take.
- Mark every press and result, and hold each result for three seconds. A take holds one shot and one person.
- To film a streamed answer, wait until the text stops changing; a count of buttons or messages goes true too early.
- Start chat shots in a new conversation, or the last take's answer is already on screen.

Done when you have looked at a sheet of frames from every take and the result can be read in it.

## 4. Cut the clips and the film

Name the seconds to keep in `tour.json`, run `cards.mjs`, then `build.py clips` and `build.py film wide` and `build.py film tall`.
Cut waiting out and say once on the page that it is cut; never speed footage up.
A clip runs 6 to 15 seconds and under 1 MB, and ends on the result. The film runs about a minute, and each caption is one plain sentence beside the product, never over it.
The tall film exists because the wide one's captions cannot be read on a phone.

Done when you have opened every `out/check-*.jpg` and found no private link, token, address, phone number, half-loaded screen or old answer in any frame.

## 5. Have a customer judge it

Give a fresh agent only the frames and the page's screenshots, cast as the customer: the trade, the years in it, never heard of the product.
Ask what it thinks the product is, what on screen is false, confusing or embarrassing, and what would make it press the button.
Check each complaint against the source. When the product said the wrong thing, fix the product and film that shot again; a new caption does not repair it.

Done when no complaint about truth or privacy is left.

## 6. Publish the page

- The first line says what the product does and for whom, with the start button beside it. The film follows at once, then the column of clips in job order.
- The film plays muted by itself, with controls. Clips loop only while on screen, with no controls or play buttons; a visitor who asked for less motion sees the finished frame.
- Each clip has a heading of a few words and one or two sentences. State once that it was recorded in the product on a sample job.
- Keep the old address working, and replace every link to the page this one retires.

Then open the served page at phone and desktop size and confirm that every video plays.
Close the sample job's private links and tasks, and close the recording machine. Save the takes, the scripts and `tour.json` where the next edit can find them: a changed screen should cost one new take, not a new tour.

Done when the served page plays end to end and an old private link from the footage no longer opens.

## Log the run

```bash
skill-run-log /film-tour --target "<app>: <n> clips and a film" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --source <page URL> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| Filming exposed flows that fail for real customers | `/prove-journeys` | the failing flows and the takes |
| The tour announces a new capability | `/launch` | the page URL and the film |
