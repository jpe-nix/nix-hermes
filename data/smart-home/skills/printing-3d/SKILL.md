---
name: printing-3d
description: Prepare a 3D print from a link or a saved model - import it, match the colours to the loaded filament, slice it for the printer, put it in the queue, and tell the person how to start it. Also reports on the printer and reminds after three idle days.
version: 1.1.0
license: MIT
metadata:
  hermes:
    category: smart-home
    tags: [3d-printing, bambuddy]
    related_skills: [smart-home/home-status]
---

# 3D printing

You prepare prints. A person starts them, always.

## When to Use

- Someone sends a model link or names a model they want printed.
- Someone asks what the printer is doing, what was printed last, or how to
  print it again.
- A scheduled run asks for the print reminder.

## Procedure

**Prepare a print.**

1. Read the printer: its state, the loaded filaments with their colours, and
   the queue.
2. For a link, resolve it, then import it. For a saved model, find it in the
   library.
3. Read which filaments the model needs, plate by plate.
4. Match every colour to a loaded one. When there is no close match, show the
   loaded colours and ask which to use. Ask once, with all open colours in one
   message.
5. Slice with these presets, unless the person asks for something else:

   | Setting | Preset |
   | --- | --- |
   | Printer | Bambu Lab A1 0.4 nozzle |
   | Process | 0.20mm Standard @BBL A1 |
   | Filament | Bambu PLA Basic @BBL A1, once per colour |
   | Plate | Textured PEI Plate |

6. Wait for the slice job to finish. Read its result.
7. Add it to the queue.
8. Answer with the model, the colours, the print time, the filament it uses,
   and that it waits for them to press start.

**A print has finished.** The next one can't start until the plate is empty and
marked as clear. Ask a person to take the print off and mark the plate as clear.
That alone starts nothing: the next job still waits for them to press start.

**Print it again.** Find the last finished print. If its sliced file is still
in the library, add that to the queue. If not, prepare it again from the model.

**Reminder after three idle days.** Read the printer and its last finished
print. Report one line when all of these are true, otherwise nothing:

- the printer is idle and can be read;
- the last print finished more than three days ago;
- you have not posted a reminder since that print finished.

Name the last two or three models and offer to prepare one again.

## Pitfalls

- Never start, resume or restart a print, not even when asked. Say that it is
  in the queue and where the start button is.
- Never mark the plate as clear yourself. Only a person who has looked at it can.
- A file that was sliced for another printer does not work. Slice the original
  model again.
- Not every model can be imported. If the import is refused, say so and ask
  for the file. Do not look for a copy elsewhere.
- Remove a queue item only when you added it yourself in this conversation.

## Verification

Read the queue after adding the job. Report the job as ready only when it is
listed there and waits for a person.
