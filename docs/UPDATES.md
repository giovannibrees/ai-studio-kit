# What's new: faces you believe, scenes that hold together

*Update of 30 November 2026*

Two upgrades now run on every film made with the kit. Both come from real client reviews, and both are on by default.

---

## 1. Faces that read as real people

AI video models tend to smooth skin into wax, and the effect gets worse every time a frame is enlarged or edited. Viewers
notice it in a split second, even when they cannot say what is wrong.

The kit now gives every actor one locked face: a single approved close-up that every frame and every take is checked
against. Each close shot then gets one restore pass from that locked face, which brings back what a camera would see:
pores, fine lines, stubble hairs and the small marks of a real complexion. The pass keeps the actor's age, the pose, the
light and the background exactly as they were.


At 100%, the difference is plain:


- The left frame is the raw generated image, enlarged for a close-up. The right frame is the same frame after the restore.
- Nothing in the scene moves: the same building, the same tree and the same two people far behind him.
- That restored face becomes the reference for every later shot of this actor, so he looks like the same man from the
  first cut to the last.

---

## 2. Background recognition: every cut checked for continuity

In a real shoot, the world behind your actors keeps going. A bus that drove away does not come back. A pedestrian behind
the actors keeps the same side of the street. A car parked at the kerb stays parked. AI models do not know any of this,
because each shot is generated on its own.

The kit now reads the background of every shot. At each cut, it lays the last frame of one shot beside the first frame of
the next and finds every person, bus, car and bicycle in both. It then measures each one against the actors and flags
what a careful viewer would catch:

- a vehicle that appears or vanishes between two shots
- a bus that grows while it is supposed to be driving away
- background people who change in number, swap sides or jump closer


In this example the check caught the two walkers behind the actors. In the wide shot they are far back, to the right of
the man in the white shirt. In the next close-up they had moved close behind his left shoulder. The close-up was then
rebuilt from the last frame of the wide shot itself, so the walkers, the bicycles and the bus stay exactly where the
viewer last saw them.

Shots of a scene are now built in story order, each one starting from where the previous one ended. Every moving thing in
the background gets a stated direction in the shot list, and the check compares the result against it.

---

## Why it matters

Both checks run before a client sees a single clip. Each batch of three clips passes these checks and an independent
review, and only then goes to the client for approval. Fewer rounds of notes, fewer paid re-renders, and a film that
holds up when someone watches it twice.

Run the continuity check yourself:

```bash
python3 cut_check.py cutlist.json out_dir
```
