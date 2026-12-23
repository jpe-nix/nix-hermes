---
name: christmas-lights
description: Run the Christmas light show - pick or change a theme, pause and resume the hourly rotation, check that the lights are on and dimmed as planned, and report a theme that did not arrive.
version: 1.1.0
license: MIT
metadata:
  hermes:
    category: smart-home
    tags: [lights, christmas, home-assistant]
    related_skills: [smart-home/home-status, smart-home/device-care]
---

# Christmas lights

Home Assistant runs the show by itself. You are in charge of it: you choose
themes when asked, pause it, watch it and report what goes wrong.

| What | How it behaves |
| --- | --- |
| Lights | The curtain, two string lights and the tree lights, always on the same theme |
| Chandelier | Five bulbs near one color, which drifts slowly through the theme's colors |
| Theme | Changes four minutes past every hour, in a fixed order |
| Hours | On 90 minutes before sunset, off 90 minutes after sunrise |
| Brightness | 100% at sunset, 5% in the middle of the night, 100% at sunrise |

## When to Use

- Someone asks for a theme, a change, a pause or a special evening.
- A scheduled run asks for the check.
- Someone says the lights look wrong.

## Procedure

**Pick a theme.** Each theme is a scene whose name starts with "Christmas".
Turn that scene on. Then set the effect with the same or the closest name on the
curtain and on the tree lights, twice, 10 seconds apart: they take themes only
through the cloud, and a command can get lost. The theme stays until the next
hourly change. To keep it longer, pause the rotation too, and say when you will
resume it.

**Pause or resume.** Turn the automation "Rotate the Govee lights through
Christmas scenes" off or on. The chandelier stops drifting while it is off.
Leave the brightness automation on.

**Check.**

1. Read the state of the curtain, both strings and the rotation.
2. Between 90 minutes before sunset and 90 minutes after sunrise, all three
   should be on, and the rotation should be on unless someone paused it. The
   tree lights and the chandelier may be off: people switch those themselves.
3. If all is well, there is nothing to report.
4. If a light is off or unavailable, turn the current theme on once, wait a
   minute and read again. If it is still wrong, report one line that names the
   light and what you tried.

**A theme that did not arrive.** Home Assistant reports the theme it sent, not
what the light shows. When a person sees something else, believe the person:

1. Ask what they see now.
2. Turn on a different theme and ask again.
3. File one task with the theme, the light, the time and what they saw.

## Pitfalls

- Never set a colour on the curtain or on a group it belongs to. That replaces
  the theme with one solid colour, which the household does not want.
- Never give the chandelier a flashing or fast changing scene. The strings and
  the curtain may be as lively as people like.
- Never switch on tree lights or chandelier bulbs that are off.
- No tests on these lights. Test on one lamp inside, and not between 23:00
  and 07:00.
- Do not repeat a failed command in a loop. Two tries, then report.

## Verification

Read the lights after every change. Report the theme and brightness Home
Assistant gives, and say "sent", not "showing", until a person confirms it.
